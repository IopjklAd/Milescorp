import os
import tempfile
import asyncio
import importlib.util
import socket
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from time import perf_counter

results = []
started = perf_counter()

def check(name, fn):
    try:
        fn()
        results.append((name, True, ""))
        print("PASS |", name)
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        results.append((name, False, error))
        print("FAIL |", name, "|", error)

def require(condition, message):
    assert condition, message

def blocked(*args, **kwargs):
    raise RuntimeError("External network disabled")

async def campaign():

    with tempfile.TemporaryDirectory(
        prefix="miles_m043_routes_"
    ) as temp:

        path = str(Path(temp) / "test.db")
        os.environ["MILES_DATABASE_PATH"] = path

        from app.config import settings

        assert Path(settings.MILES_DATABASE_PATH).resolve() == Path(path).resolve()

        from app.services.database import db

        assert Path(db.db_path).resolve() == Path(path).resolve()

        try:
            conn = db._get_connection()

            spec = importlib.util.spec_from_file_location(
                "test_migration",
                Path("migrate_0.2.0.py")
            )

            migration = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(migration)

            print("\n=== MIGRATION SETUP ===")

            assert migration.migrate_v020(path)

            from app.main import app
            from app.routes import sensors
            from app.providers.base import SimulatedProvider
            from app.services.sensor_service import SensorService
            from app.models.sensor import SensorType
            import httpx

            provider = SimulatedProvider()
            sid = "esp32_default"

            provider.set_sensor_config(
                "pressure_test",
                type=SensorType.PRESSURE
            )

            service = SensorService(provider, db)

            now = datetime.now(timezone.utc)

            conn.executemany(
                """INSERT INTO sensor_config
                   (sensor_id, unit, location)
                   VALUES (?, ?, ?)""",
                [
                    (sid, "\u00b0C", "test"),
                    ("pressure_test", "hPa", "test")
                ]
            )

            data = [
                (sid, 20.0, "\u00b0C", "simulated"),
                (sid, 22.0, "\u00b0C", "simulated"),
                (sid, 24.0, "\u00b0C", "simulated"),
                ("pressure_test", 1000.0, "hPa", "simulated"),
                ("pressure_test", 1020.0, "hPa", "simulated")
            ]

            for i, (sensor_id, value, unit, origin) in enumerate(data):
                stamp = (
                    now - timedelta(seconds=60-i)
                ).isoformat()

                conn.execute(
                    """INSERT INTO sensor_readings
                       (timestamp, sensor_id, value, unit,
                        metadata_json, data_origin, data_validity)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        stamp, sensor_id, value, unit,
                        "{}", origin, "valid"
                    )
                )

            conn.commit()

            print("\n=== CAMPAIGN 1 - SERVICE READS ===")

            check("S01 Latest value", lambda: require(
                service.get_last_measurement(sid)["value"] == 24.0,
                "Incorrect latest value"
            ))

            check("S02 Sensor ID", lambda: require(
                service.get_last_measurement(sid)["sensor_id"] == sid,
                "Incorrect sensor ID"
            ))

            check("S03 Count", lambda: require(
                service.count_measurements(sid) == 3,
                "Incorrect count"
            ))

            check("S04 History", lambda: require(
                len(service.get_measurements_history(sid)) == 3,
                "Incorrect history"
            ))

            check("S05 Pagination", lambda: require(
                service.get_measurements_history(
                    sid, limit=1, offset=1
                )[0]["value"] == 22.0,
                "Incorrect pagination"
            ))

            check("S06 Date filter", lambda: require(
                service.count_measurements(
                    sid,
                    start_time=now-timedelta(seconds=59)
                ) == 2,
                "Incorrect date filter"
            ))

            check("S07 Unknown sensor", lambda: require(
                service.get_last_measurement("unknown") is None,
                "Unexpected measurement"
            ))

            check("S08 Empty history", lambda: require(
                service.get_measurements_history("unknown") == [],
                "Unexpected history"
            ))

            print("\n=== CAMPAIGN 2 - APPLICATION ===")

            check("A01 Application import", lambda: require(
                app is not None, "Application missing"
            ))

            check("A02 OpenAPI", lambda: require(
                "paths" in app.openapi(),
                "OpenAPI missing"
            ))

            print("APPLICATION VERSION:", app.version)

            async def simulated_provider():
                return provider

            transport = httpx.ASGITransport(
                app=app,
                raise_app_exceptions=False
            )

            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://testserver"
            ) as client:

                prefix = "/api/v1/sensors"

                response = await client.get(prefix)

                check("A03 Default mode empty inventory", lambda: require(
                    response.status_code == 200 and
                    response.json()["total"] == 0,
                    f"Unexpected default inventory: {response.text}"
                ))

                app.dependency_overrides[
                    sensors.get_provider
                ] = simulated_provider

                print("\n=== CAMPAIGN 3 - API ROUTES ===")

                routes = [
                    ("R01", prefix, 200),
                    ("R02", prefix+"/"+sid, 200),
                    ("R03", prefix+"/"+sid+"/last", 200),
                    ("R04", prefix+"/"+sid+"/history", 200),
                    ("R05", prefix+"/availability", 200),
                    ("R06", prefix+"/telemetry", 200),
                    ("R07", prefix+"/unknown", 404),
                    ("R08", prefix+"/unknown/last", 404),
                    ("R09", prefix+"/"+sid+"/history?limit=-1", 422),
                    ("R10", prefix+"/"+sid+"/history?offset=-1", 422),
                    ("R11", prefix+"/"+sid+"/history?limit=1001", 422),
                    ("R12", prefix+"?origin=invalid", 422),
                    ("R13", "/openapi.json", 200),
                    ("R14", "/docs", 200),
                    ("R15", "/", 200)
                ]

                for name, url, expected in routes:
                    response = await client.get(url)

                    check(
                        name+" "+url,
                        lambda r=response, e=expected: require(
                            r.status_code == e,
                            f"Expected {e}, got {r.status_code}: {r.text[:250]}"
                        )
                    )

                print("\n=== CAMPAIGN 4 - RESPONSE CONTENT ===")

                response = await client.get(
                    prefix+"/"+sid+"/last"
                )

                check("C01 Latest reading", lambda: require(
                    response.json()["value"] == 24.0,
                    "Incorrect reading"
                ))

                check("C02 Provenance", lambda: require(
                    response.json()["data_origin"] == "simulated",
                    "Incorrect origin"
                ))

                response = await client.get(
                    prefix+"/"+sid+"/history?limit=1&offset=1"
                )

                check("C03 Pagination content", lambda: require(
                    response.json()["measurements"][0]["value"] == 22.0,
                    "Incorrect page"
                ))

                check("C04 Pagination total", lambda: require(
                    response.json()["total"] == 3,
                    "Incorrect total"
                ))

                response = await client.get(prefix+"/telemetry")

                def telemetry():
                    groups = response.json()["statistics"]
                    by_unit = {g["unit"]: g for g in groups}

                    assert len(groups) == 2
                    assert by_unit["\u00b0C"]["average"] == 22.0
                    assert by_unit["hPa"]["average"] == 1010.0
                    assert response.json()["average_value"] is None

                check("C05 Separated statistics", telemetry)

                app.dependency_overrides.clear()

            print("\n=== CAMPAIGN 5 - DATABASE INTEGRITY ===")

            check("D01 Integrity", lambda: require(
                conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
                "SQLite integrity failure"
            ))

            check("D02 Foreign keys", lambda: require(
                conn.execute("PRAGMA foreign_key_check").fetchall() == [],
                "Foreign key violations"
            ))

            check("D03 Schema version", lambda: require(
                conn.execute("PRAGMA user_version").fetchone()[0] == 2,
                "Incorrect schema version"
            ))

        finally:
            db.close()

async def main():
    with patch.object(socket.socket, "connect", blocked), \
         patch.object(socket.socket, "connect_ex", blocked), \
         patch.object(socket, "create_connection", blocked):
        await campaign()

try:
    asyncio.run(main())
except Exception:
    import traceback
    traceback.print_exc()
finally:
    passed = sum(ok for _, ok, _ in results)

    print("\n=== FINAL API REPORT ===")
    print("TOTAL EXECUTED:", len(results))
    print("PASS:", passed)
    print("FAIL:", len(results)-passed)
    print("DURATION:", round(perf_counter()-started, 3), "seconds")

    print("\n=== FAILURES ===")
    for name, ok, error in results:
        if not ok:
            print(name, ":", error)

    print("CAMPAIGN COMPLETE")
