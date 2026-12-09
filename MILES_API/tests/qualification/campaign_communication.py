import os
import asyncio
import tempfile
import httpx
import socket
import sys

from pathlib import Path
from unittest.mock import AsyncMock, patch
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
    prefix="miles_monitor_tests_"
) as temp:

    root = Path(temp)

    os.environ["MILES_DATABASE_PATH"] = str(root / "test.db")
    os.environ["MILES_LOG_PATH"] = str(root / "test.log")
    os.environ["ESP32_HOST"] = "127.0.0.1"
    os.environ["ESP32_PORT"] = "1"

    with patch.object(socket.socket, "connect", guarded_connect), \
         patch.object(socket.socket, "connect_ex", guarded_connect_ex), \
         patch.object(socket, "create_connection", blocked):

        from app.services.device_monitor import ESP32Monitor
        from app.services.esp32_client import ESP32Client

        async def campaign():

            print("\n=== CAMPAIGN 1 - MONITOR STATES ===")

            client = ESP32Client()
            client.status = AsyncMock()

            monitor = ESP32Monitor(
                client, poll_interval_seconds=1
            )

            good = {
                "online": True,
                "latency_ms": 12.5,
                "firmware": "TEST_ONLY",
                "uptime_ms": 1500,
                "free_heap": 100000,
                "request_count": 8,
                "reconnect_count": 3,
                "rssi": -60,
                "wifi_channel": 6
            }

            bad = {
                "online": False,
                "last_error": "Simulated timeout"
            }

            check("M01 Initial unavailable",
                  not monitor.is_available)

            client.status.return_value = good
            await monitor._poll()

            check("M02 Successful contact",
                  monitor.is_available)

            check("M03 Firmware information",
                  monitor.firmware_version == "TEST_ONLY"
                  and monitor.free_heap == 100000
                  and monitor.rssi == -60
                  and monitor.wifi_channel == 6)

            transitions = monitor.offline_to_online_count
            await monitor._poll()

            check("M04 Repeated success no transition",
                  monitor.offline_to_online_count == transitions)

            client.status.return_value = bad
            await monitor._poll()

            check("M05 Online to offline",
                  not monitor.is_available
                  and monitor.online_to_offline_count == 1)

            await monitor._poll()

            check("M06 Consecutive failures",
                  monitor.consecutive_failures == 2)

            check("M07 No duplicate transition",
                  monitor.online_to_offline_count == 1)

            check("M08 Error retained",
                  monitor.last_error == "Simulated timeout")

            client.status.return_value = good
            await monitor._poll()

            check("M09 Successful recovery",
                  monitor.is_available
                  and monitor.consecutive_failures == 0
                  and monitor.last_error is None)

            check("M10 Reconnection counter",
                  monitor.offline_to_online_count
                  == transitions + 1)

            client.status.side_effect = RuntimeError(
                "Injected failure"
            )

            await monitor._poll()

            check("M11 Exception handled",
                  not monitor.is_available
                  and monitor.last_error == "Injected failure")

            client.status.side_effect = None
            client.status.return_value = good

            print("\n=== CAMPAIGN 2 - LIFECYCLE ===")

            await monitor.start()

            first_task = monitor._task

            try:
                await monitor.start()

                check("L01 Start idempotence",
                      monitor._task is first_task)

                await asyncio.sleep(0.02)

                check("L02 Background polling",
                      monitor.is_available
                      and monitor.get_status()["is_running"])

            finally:
                await monitor.stop()

            check("L03 Clean stop",
                  monitor._task is None
                  and not monitor.get_status()["is_running"]
                  and first_task.done())

            await monitor.stop()

            check("L04 Stop idempotence",
                  monitor._task is None)

            await client.close()

            print("\n=== CAMPAIGN 3 - HTTP ROBUSTNESS ===")

            async def request_test(name, handler,
                                   method, predicate):

                c = ESP32Client()

                c._client = httpx.AsyncClient(
                    transport=httpx.MockTransport(handler),
                    trust_env=False
                )

                try:
                    value = await getattr(c, method)()
                    check(name, predicate(value))

                except Exception as exc:
                    print("EXCEPTION:", repr(exc))
                    check(name, False)

                finally:
                    await c.close()

            await request_test(
                "H01 Valid JSON",
                lambda r: httpx.Response(
                    200, json={"firmware": "TEST_ONLY"}
                ),
                "health",
                lambda x: x["online"]
                    and x["firmware_version"] == "TEST_ONLY"
            )

            await request_test(
                "H02 HTTP 404",
                lambda r: httpx.Response(404, json={}),
                "health",
                lambda x: not x["online"]
                    and x["last_error"] == "HTTP 404"
            )

            await request_test(
                "H03 HTTP 500",
                lambda r: httpx.Response(500, json={}),
                "status",
                lambda x: not x["online"]
            )

            await request_test(
                "H04 Invalid JSON syntax",
                lambda r: httpx.Response(
                    200, text="invalid-json"
                ),
                "health",
                lambda x: isinstance(x, dict)
                    and x["firmware_version"] is None
            )

            await request_test(
                "H05 JSON list",
                lambda r: httpx.Response(
                    200, json=[1, 2, 3]
                ),
                "status",
                lambda x: isinstance(x, dict)
                    and x["firmware"] is None
            )

            await request_test(
                "H06 JSON scalar",
                lambda r: httpx.Response(
                    200, json=42
                ),
                "health",
                lambda x: isinstance(x, dict)
                    and x["firmware_version"] is None
            )

            def timeout_handler(request):
                raise httpx.ReadTimeout(
                    "Simulated timeout", request=request
                )

            await request_test(
                "H07 Timeout handling",
                timeout_handler,
                "health",
                lambda x: not x["online"]
                    and "Timeout" in x["last_error"]
            )

            def connection_handler(request):
                raise httpx.ConnectError(
                    "Simulated failure", request=request
                )

            await request_test(
                "H08 Connection error",
                connection_handler,
                "status",
                lambda x: not x["online"]
                    and x["last_error"] is not None
            )

            await request_test(
                "H09 Legacy WiFi channel",
                lambda r: httpx.Response(
                    200, json={"channel": 11}
                ),
                "telemetry",
                lambda x: x["wifi_channel"] == 11
            )

        asyncio.run(campaign())

print("\n=== FINAL COMMUNICATION REPORT ===")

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

sys.exit(0 if len(results) == 24 and failed == 0 else 1)
