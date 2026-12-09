import os
import sys
import asyncio
import socket
import tempfile
import httpx

from pathlib import Path
from unittest.mock import patch
from time import perf_counter

results = []
started = perf_counter()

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

def check(name, condition):
    results.append((name, bool(condition)))
    print("PASS" if condition else "FAIL", "|", name)

with tempfile.TemporaryDirectory(
    prefix="miles_integrity_tests_"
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

        assert Path(settings.MILES_DATABASE_PATH).resolve() == (
            root / "test.db"
        ).resolve()

        from app.services.database import db
        from app.services.sensor_service import SensorService
        from app.providers.base import SimulatedProvider
        from app.models.sensor import SensorType, DataOrigin
        from app.routes import sensors
        from app.main import app

        provider = SimulatedProvider()
        service = SensorService(provider, db)

        sid = "integrity_sensor"

        provider.set_sensor_config(
            sid, type=SensorType.TEMPERATURE
        )

        try:
            print("\n=== CAMPAIGN 1 - PROVENANCE ===")

            reg = service.record_measurement(
                sid, 23.5, "\u00b0C"
            )

            check("P01 Initial recording",
                  reg is not None)

            check("P02 Stored provenance",
                  service.get_last_measurement(sid)
                  ["data_origin"] == "simulated")

            reg = service.record_measurement(
                sid, 24.0, "\u00b0C",
                data_origin=DataOrigin.REAL
            )

            check("P03 Origin spoof protection",
                  reg is not None
                  and reg.data_origin == DataOrigin.SIMULATED)

            print("\n=== CAMPAIGN 2 - API ISOLATION ===")

            async def simulated_provider():
                return provider

            async def api_tests():

                transport = httpx.ASGITransport(
                    app=app,
                    raise_app_exceptions=False
                )

                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://testserver"
                ) as client:

                    app.dependency_overrides.pop(
                        sensors.get_provider, None
                    )

                    base = "/api/v1/sensors"

                    r = await client.get(base)

                    check("I01 Normal inventory empty",
                          r.status_code == 200
                          and r.json()["total"] == 0)

                    r = await client.get(
                        base + "/" + sid
                    )

                    check("I02 Normal sensor hidden",
                          r.status_code == 404)

                    r = await client.get(
                        base + "/" + sid + "/last"
                    )

                    check("I03 Normal latest hidden",
                          r.status_code == 404)

                    r = await client.get(
                        base + "/" + sid + "/history"
                    )

                    check(
                        "I04 Normal history hidden",
                        r.status_code == 404
                        or (
                            r.status_code == 200
                            and r.json()["total"] == 0
                            and r.json()["measurements"] == []
                        )
                    )

                    r = await client.get(
                        base + "/telemetry"
                    )

                    check("I05 Normal telemetry isolated",
                          r.status_code == 200
                          and r.json()["total_measurements"] == 0
                          and r.json()["statistics"] == [])

                    app.dependency_overrides[
                        sensors.get_provider
                    ] = simulated_provider

                    r = await client.get(base)

                    check("I06 Simulation inventory",
                          r.status_code == 200
                          and any(
                              x["id"] == sid
                              for x in r.json()["sensors"]
                          ))

                    r = await client.get(
                        base + "/" + sid + "/last"
                    )

                    check("I07 Simulation latest",
                          r.status_code == 200
                          and r.json()["data_origin"]
                          == "simulated")

                    r = await client.get(
                        base + "/" + sid + "/history"
                    )

                    check("I08 Simulation history",
                          r.status_code == 200
                          and r.json()["total"] == 2)

                    r = await client.get(
                        base + "/telemetry"
                    )

                    check("I09 Simulation telemetry",
                          r.status_code == 200
                          and r.json()["total_measurements"] == 2)

            asyncio.run(api_tests())

            print("\n=== CAMPAIGN 3 - RESTORATION ===")

            db.close()

            restored_provider = SimulatedProvider()

            restored_service = SensorService(
                restored_provider, db
            )

            state = restored_service.get_sensor_state(sid)

            check("R01 Persistent inventory",
                  state is not None)

            check("R02 Persistent latest value",
                  state is not None
                  and state.last_reading == 24.0)

            check("R03 Persistent history",
                  restored_service.count_measurements(sid)
                  == 2)

            reg = restored_service.record_measurement(
                sid, 24.5, "\u00b0C"
            )

            check("R04 Recording after restoration",
                  reg is not None)

            check("R05 Restored measurement count",
                  restored_service.count_measurements(sid)
                  == 3)

            print("\n=== CAMPAIGN 4 - TRANSACTIONS ===")

            before = service.count_measurements(sid)

            with patch.object(
                service,
                "_store_measurement",
                side_effect=RuntimeError(
                    "Injected storage error"
                )
            ):

                reg = service.record_measurement(
                    sid, 25.0, "\u00b0C"
                )

            check("T01 Storage error reported",
                  reg is None)

            check("T02 No write after storage error",
                  service.count_measurements(sid)
                  == before)

            with patch.object(
                provider,
                "add_measurement",
                side_effect=RuntimeError(
                    "Injected provider error"
                )
            ):

                reg = service.record_measurement(
                    sid, 26.0, "\u00b0C"
                )

            after = service.count_measurements(sid)

            print("COUNT BEFORE:", before)
            print("COUNT AFTER:", after)
            print("RETURNED SUCCESS:", reg is not None)

            check(
                "T03 Return consistent with commit",
                (reg is not None and after == before + 1)
                or (reg is None and after == before)
            )

            check("T04 Database integrity",
                  db._get_connection().execute(
                      "PRAGMA integrity_check"
                  ).fetchone()[0] == "ok")

            check("T05 Foreign key integrity",
                  db._get_connection().execute(
                      "PRAGMA foreign_key_check"
                  ).fetchall() == [])

        finally:
            app.dependency_overrides.clear()
            db.close()

print("\n=== FINAL INTEGRITY REPORT ===")

passed = sum(ok for _, ok in results)
failed = len(results) - passed

print("TOTAL:", len(results))
print("PASS:", passed)
print("FAIL:", failed)
print("DURATION:", round(perf_counter()-started, 3))

print("\n=== FAILURES ===")

for name, ok in results:
    if not ok:
        print(name)

print("CAMPAIGN COMPLETE")

sys.exit(0 if len(results) == 22 and failed == 0 else 1)
