import os
import sys
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch, AsyncMock
from time import perf_counter

started = perf_counter()

original_connect = socket.socket.connect
original_connect_ex = socket.socket.connect_ex

def internal_address(address):
    return (
        isinstance(address, tuple)
        and len(address) >= 2
        and address[0] in {"127.0.0.1", "::1"}
        and address[1] != 1
    )

def guarded_connect(sock, address):
    if internal_address(address):
        return original_connect(sock, address)
    raise OSError("External network disabled")

def guarded_connect_ex(sock, address):
    if internal_address(address):
        return original_connect_ex(sock, address)
    raise OSError("External network disabled")


def blocked(*args, **kwargs):
    raise OSError("External network disabled for tests")

with tempfile.TemporaryDirectory(
    prefix="miles_pytest_"
) as temp:

    root = Path(temp)

    os.environ["MILES_DATABASE_PATH"] = str(root / "test.db")
    os.environ["MILES_LOG_PATH"] = str(root / "test.log")
    os.environ["ESP32_HOST"] = "127.0.0.1"
    os.environ["ESP32_PORT"] = "1"
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"

    with patch.object(socket.socket, "connect", guarded_connect), \
         patch.object(socket.socket, "connect_ex", guarded_connect_ex), \
         patch.object(socket, "create_connection", blocked):

        from app.config import settings

        assert Path(settings.MILES_DATABASE_PATH).resolve() == (
            root / "test.db"
        ).resolve()

        assert settings.ESP32_HOST == "127.0.0.1"

        from app.services.database import db
        from app.services.device_monitor import esp32_monitor

        import pytest

        print("DATABASE ISOLATED")
        print("NETWORK CONNECTIONS BLOCKED")
        print("ESP32 MONITOR DISABLED")

        files = [
            "tests/test_database.py",
            "tests/test_health.py",
            "tests/test_providers.py",
            "tests/test_timing.py",
            "tests/test_tool_integration.py",
            "../tests/test_sensor_models.py"
        ]

        with patch.object(
            esp32_monitor, "start", new_callable=AsyncMock
        ), patch.object(
            esp32_monitor, "stop", new_callable=AsyncMock
        ):

            try:
                code = pytest.main([
                    *files,
                    "-p", "pytest_asyncio.plugin",
                    "--import-mode=importlib",
                    "--continue-on-collection-errors",
                    "-p", "no:cacheprovider",
                    "--basetemp", str(root / "pytest"),
                    "--tb=short",
                    "-v",
                    "-ra"
                ])
            finally:
                db.close()

        print("\n=== FINAL PYTEST REPORT ===")
        print("EXIT CODE:", int(code))
        print("DURATION:", round(perf_counter()-started, 3))
        print("CAMPAIGN COMPLETE")

sys.exit(int(code))
