import os
import sys
import asyncio
import socket
import sqlite3
import tempfile
import httpx

from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from contextlib import closing
from time import perf_counter

results = []
started = perf_counter()

def check(name, condition):
    results.append((name, bool(condition)))
    print("PASS" if condition else "FAIL", "|", name)

def raises(error, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except error:
        return True
    return False

original_connect = socket.socket.connect
original_connect_ex = socket.socket.connect_ex

def internal(address):
    return (
        isinstance(address, tuple)
        and len(address) >= 2
        and address[0] in {"127.0.0.1", "::1"}
        and address[1] != 1
    )

def guarded_connect(sock, address):
    if internal(address):
        return original_connect(sock, address)
    raise OSError("External network disabled")

def guarded_connect_ex(sock, address):
    if internal(address):
        return original_connect_ex(sock, address)
    raise OSError("External network disabled")

def blocked(*args, **kwargs):
    raise OSError("External network disabled")

with tempfile.TemporaryDirectory(
    prefix="miles_extended_tests_"
) as temp:

    root = Path(temp)

    os.environ["MILES_DATABASE_PATH"] = str(root / "test.db")
    os.environ["MILES_LOG_PATH"] = str(root / "test.log")
    os.environ["ESP32_HOST"] = "127.0.0.1"
    os.environ["ESP32_PORT"] = "1"

    with patch.object(socket.socket, "connect", guarded_connect), \
         patch.object(socket.socket, "connect_ex", guarded_connect_ex), \
         patch.object(socket, "create_connection", blocked):

        from app.config import settings
        from app.models.sensor import SensorType, DataValidity
        from app.providers.base import SimulatedProvider
        from app.services.database import db
        from app.services.schema import initialize_schema
        from app.services.sensor_service import SensorService
        from app.routes import sensors, web
        from app.main import app

        assert Path(settings.MILES_DATABASE_PATH).resolve() == (
            root / "test.db"
        ).resolve()

        provider = SimulatedProvider()
        svc = SensorService(provider, db)

        sid = "extended_temperature"
        unit = "\u00b0C"

        provider.set_sensor_config(
            sid, type=SensorType.TEMPERATURE
        )

        try:
            # 1. Invalid write requests

            print("\n=== WRITE VALIDATION ===")

            for name, sensor_id, metadata in [
                ("W01 Empty ID", "", None),
                ("W02 Blank ID", "   ", None),
                ("W03 Non-string ID", 123, None),
                ("W04 Unknown sensor", "missing_sensor", None),
                ("W05 Invalid metadata", sid, ["invalid"]),
            ]:
                reg = svc.record_measurement(
                    sensor_id, 23.5, unit,
                    metadata=metadata
                )

                check(name, reg is None)

            assert svc.count_measurements(sid) == 0

            first = svc.record_measurement(
                sid, 20.0, unit
            )

            second = svc.record_measurement(
                sid, 21.0, unit
            )

            assert first is not None
            assert second is not None

            # 2. History and pagination

            print("\n=== HISTORY VALIDATION ===")

            now = datetime.now(timezone.utc)

            check(
                "H01 Negative offset rejected",
                raises(
                    ValueError,
                    svc.get_measurements_history,
                    sid, offset=-1
                )
            )

            check(
                "H02 Zero limit rejected",
                raises(
                    ValueError,
                    svc.get_measurements_history,
                    sid, limit=0
                )
            )

            history = svc.get_measurements_history(
                sid, offset=1
            )

            check("H03 Offset without limit",
                  len(history) == 1)

            check(
                "H04 Naive date rejected",
                raises(
                    ValueError,
                    svc.get_measurements_history,
                    sid,
                    start_time=now.replace(tzinfo=None)
                )
            )

            check(
                "H05 Reversed interval rejected",
                raises(
                    ValueError,
                    svc.get_measurements_history,
                    sid,
                    start_time=now,
                    end_time=now-timedelta(hours=1)
                )
            )

            check(
                "H06 End date filter",
                svc.count_measurements(
                    sid,
                    end_time=now-timedelta(hours=1)
                ) == 0
                and svc.count_measurements(
                    sid, end_time=now
                ) == 2
            )

            # 3. Physical validity of simulated values

            print("\n=== VALUE VALIDITY ===")

            validity_cases = [
                ("V01 Negative humidity",
                 SensorType.HUMIDITY, "%RH", -1, False),

                ("V02 Humidity above 100",
                 SensorType.HUMIDITY, "%", 101, False),

                ("V03 Humidity lower boundary",
                 SensorType.HUMIDITY, "%", 0, True),

                ("V04 Humidity upper boundary",
                 SensorType.HUMIDITY, "%RH", 100, True),

                ("V05 Below absolute zero K",
                 SensorType.TEMPERATURE, "K", -1, False),

                ("V06 Below absolute zero C",
                 SensorType.TEMPERATURE, unit, -274, False),

                ("V07 Below absolute zero F",
                 SensorType.TEMPERATURE,
                 "\u00b0F", -460, False),

                ("V08 Absolute zero boundary",
                 SensorType.TEMPERATURE, "K", 0, True),
            ]

            for index, case in enumerate(validity_cases):

                name, kind, u, value, valid = case

                test_sid = f"validity_{index}"

                provider.set_sensor_config(
                    test_sid, type=kind
                )

                reg = svc.record_measurement(
                    test_sid, value, u
                )

                latest = svc.get_last_measurement(
                    test_sid
                )

                expected = (
                    DataValidity.VALID
                    if valid else DataValidity.INVALID
                )

                check(
                    name,
                    reg is not None
                    and latest is not None
                    and reg.data_validity == expected
                    and latest["data_validity"] == expected.value
                )

            # 4. Sensor type detection

            print("\n=== SENSOR TYPE DETECTION ===")

            for name, u, expected in [
                ("D01 Celsius", unit,
                 SensorType.TEMPERATURE),
                ("D02 Kelvin", "K",
                 SensorType.TEMPERATURE),
                ("D03 Humidity percent", "%",
                 SensorType.HUMIDITY),
                ("D04 Humidity relative", "%RH",
                 SensorType.HUMIDITY),
                ("D05 Pressure", "hPa",
                 SensorType.PRESSURE),
                ("D06 Generic unit", "dBm",
                 SensorType.GENERIC),
            ]:
                check(
                    name,
                    svc._detect_sensor_type(u) == expected
                )

            # 5. Legacy metadata compatibility

            print("\n=== METADATA DECODING ===")

            for name, raw, expected in [
                ("M01 Null metadata", None, {}),
                ("M02 Empty metadata", "", {}),
                ("M03 JSON object", '{"test": 1}',
                 {"test": 1}),
                ("M04 Legacy text", "legacy",
                 {"legacy_raw": "legacy"}),
                ("M05 JSON array", "[1, 2]",
                 {"legacy_value": [1, 2]}),
                ("M06 JSON scalar", "42",
                 {"legacy_value": 42}),
            ]:
                check(
                    name,
                    svc._decode_metadata(raw) == expected
                )

            # 6. Transaction safety

            print("\n=== TRANSACTION SAFETY ===")

            latest = svc.get_last_measurement(sid)

            stamp = datetime.fromisoformat(
                latest["timestamp_utc"]
            )

            before = svc.count_measurements(sid)

            duplicate = svc._store_measurement(
                second, stamp
            )

            check(
                "T01 Duplicate transaction rejected",
                duplicate is False
                and svc.count_measurements(sid) == before
            )

            conn = db._get_connection()

            conn.execute("BEGIN")

            try:
                check(
                    "T02 Active transaction protection",
                    raises(
                        RuntimeError,
                        svc._store_measurement,
                        second,
                        datetime.now(timezone.utc)
                    )
                    and conn.in_transaction
                )
            finally:
                conn.rollback()

            reg = svc.record_measurement(
                sid, 294.0, "K"
            )

            check(
                "T03 Persisted unit cannot change",
                reg is None
                and svc.count_measurements(sid) == before
            )

            check(
                "T04 Naive duplicate timestamp rejected",
                raises(
                    ValueError,
                    svc.is_duplicate,
                    sid, 21.0, unit,
                    now.replace(tzinfo=None)
                )
            )

            # 7. Unavailable provider

            print("\n=== UNAVAILABLE PROVIDER ===")

            unavailable = sensors.UnavailableProvider()

            check(
                "P01 No supported sensors",
                unavailable.supported_sensor_types == ()
            )

            check(
                "P02 Sensor unavailable",
                unavailable.get_sensor(sid) is None
            )

            check(
                "P03 Measurement unavailable",
                unavailable.get_measurement(sid) is None
            )

            check(
                "P04 State mutation refused",
                raises(
                    RuntimeError,
                    unavailable.update_sensor_state,
                    sid, True
                )
            )

            # 8. API validation

            print("\n=== API VALIDATION ===")

            async def simulated_provider():
                return provider

            async def api_tests():

                app.dependency_overrides[
                    sensors.get_provider
                ] = simulated_provider

                transport = httpx.ASGITransport(
                    app=app,
                    raise_app_exceptions=False
                )

                base = "/api/v1/sensors"

                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://testserver"
                ) as client:

                    r = await client.get(
                        base, params={"origin": "simulated"}
                    )

                    check(
                        "A01 Simulated origin filter",
                        r.status_code == 200
                        and r.json()["total"] > 0
                    )

                    r = await client.get(
                        base, params={"origin": "real"}
                    )

                    check(
                        "A02 Real origin filter",
                        r.status_code == 200
                        and r.json()["total"] == 0
                    )

                    endpoint = base + "/" + sid + "/history"

                    r = await client.get(
                        endpoint,
                        params={
                            "start": now.isoformat(),
                            "end": (
                                now-timedelta(hours=1)
                            ).isoformat()
                        }
                    )

                    check(
                        "A03 Reversed API date range",
                        r.status_code == 422
                    )

                    r = await client.get(
                        endpoint,
                        params={
                            "start": now.replace(
                                tzinfo=None
                            ).isoformat()
                        }
                    )

                    check(
                        "A04 Naive API date",
                        r.status_code == 422
                    )

                response = await web.root_web()

                check(
                    "A05 HTML response",
                    response.status_code == 200
                    and b"<!DOCTYPE html>" in response.body
                )

            asyncio.run(api_tests())

            # 9. SQLite schema protection

            print("\n=== SCHEMA PROTECTION ===")

            with closing(sqlite3.connect(":memory:")) as test_conn:

                test_conn.execute("BEGIN")

                check(
                    "S01 Active schema transaction rejected",
                    raises(
                        RuntimeError,
                        initialize_schema,
                        test_conn
                    )
                    and test_conn.in_transaction
                )

                test_conn.rollback()

            with closing(sqlite3.connect(":memory:")) as test_conn:

                test_conn.executescript("""
                    CREATE TABLE parent (
                        id INTEGER PRIMARY KEY
                    );

                    CREATE TABLE child (
                        parent_id INTEGER REFERENCES parent(id)
                    );

                    INSERT INTO child VALUES (999);
                """)

                check(
                    "S02 Foreign key violation rejected",
                    raises(
                        RuntimeError,
                        initialize_schema,
                        test_conn
                    )
                )

            assert db._get_connection().execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

            assert not db._get_connection().execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        finally:
            app.dependency_overrides.clear()
            db.close()

print("\n=== FINAL EXTENDED REPORT ===")

passed = sum(ok for _, ok in results)
failed = len(results)-passed

print("TOTAL:", len(results))
print("PASS:", passed)
print("FAIL:", failed)
print("DURATION:", round(perf_counter()-started, 3))

print("\n=== FAILURES ===")

for name, ok in results:
    if not ok:
        print(name)

print("CAMPAIGN COMPLETE")

sys.exit(0 if len(results) == 46 and failed == 0 else 1)