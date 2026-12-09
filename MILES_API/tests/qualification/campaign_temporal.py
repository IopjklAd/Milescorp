import os
import sys
import socket
import tempfile

from pathlib import Path
from unittest.mock import patch

results = []

def check(name, condition):
    results.append(bool(condition))
    print("PASS" if condition else "FAIL", "|", name)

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

os.environ["ESP32_HOST"] = "127.0.0.1"
os.environ["ESP32_PORT"] = "1"

with patch.object(socket.socket, "connect", guarded_connect), \
     patch.object(socket.socket, "connect_ex", guarded_connect_ex), \
     patch.object(socket, "create_connection", blocked):

    with tempfile.TemporaryDirectory(
        prefix="miles_temporal_tests_"
    ) as temp:

        root = Path(temp)

        os.environ["MILES_DATABASE_PATH"] = str(root / "test.db")
        os.environ["MILES_LOG_PATH"] = str(root / "test.log")

        from datetime import datetime, timezone, timedelta
        from pydantic import ValidationError

        from app.models.sensor import Sensor
        from app.services.database import db
        from app.services.sensor_service import SensorService
        from app.providers.base import SimulatedProvider

        def sensor(**kwargs):
            return Sensor(
                id="temporal_sensor",
                type="temperature",
                **kwargs
            )

        def rejected(**kwargs):
            try:
                sensor(**kwargs)
                return False
            except ValidationError:
                return True

        now = datetime.now(timezone.utc)

        check("E01 Naive contact rejected",
              rejected(last_seen=now.replace(tzinfo=None)))

        check("E02 Naive reading rejected",
              rejected(last_reading_at=now.replace(tzinfo=None)))

        check("E03 Future contact rejected",
              rejected(last_seen=now+timedelta(minutes=1)))

        check("E04 Future reading rejected",
              rejected(last_reading_at=now+timedelta(minutes=1)))

        offset = timezone(timedelta(hours=2))

        x = sensor(
            last_seen=now.astimezone(offset),
            last_reading_at=now.astimezone(offset)
        )

        check("E05 Contact normalized UTC",
              x.last_seen.tzinfo == timezone.utc)

        check("E06 Reading normalized UTC",
              x.last_reading_at.tzinfo == timezone.utc)

        check("E07 Timestamp preserved",
              x.last_reading_at == now)

        check("E08 Recent contact",
              sensor(last_seen=now).is_online())

        check("E09 Expired contact",
              not sensor(
                  last_seen=now-timedelta(seconds=301)
              ).is_online())

        check("E10 Fresh reading",
              sensor(last_reading_at=now).is_data_fresh())

        check("E11 Expired reading",
              not sensor(
                  last_reading_at=now-timedelta(seconds=301)
              ).is_data_fresh())

        check("E12 Missing contact",
              not sensor().is_online())

        check("E13 Missing reading",
              not sensor().is_data_fresh())

        check("E14 Explicit offline",
              not sensor(
                  online=False, last_seen=now
              ).is_online())

        try:
            x.last_seen = now+timedelta(hours=1)
            assignment_rejected = False
        except ValidationError:
            assignment_rejected = True

        check("E15 Invalid assignment rejected",
              assignment_rejected)

        check("E16 Assignment state preserved",
              x.last_seen == now)

        provider = SimulatedProvider()

        sid = "temporal_sensor"

        provider.set_sensor_config(
            sid, type="temperature"
        )

        svc = SensorService(provider, db)

        try:
            reg = svc.record_measurement(
                sid, 23.5, "\u00b0C"
            )

            check("E17 Normal recording",
                  reg is not None)

            check("E18 Stored measurement fresh",
                  not svc.is_stale(sid))

            conn = db._get_connection()

            for name, stamp, expected in [
                (
                    "E19 Old stored measurement",
                    now-timedelta(seconds=301),
                    True
                ),
                (
                    "E20 Future stored measurement",
                    now+timedelta(minutes=1),
                    True
                ),
                (
                    "E21 Naive stored measurement",
                    now.replace(tzinfo=None),
                    True
                )
            ]:
                with conn:
                    conn.execute(
                        "UPDATE sensor_readings "
                        "SET timestamp = ? "
                        "WHERE sensor_id = ?",
                        (stamp.isoformat(), sid)
                    )

                check(name, svc.is_stale(sid) == expected)

            check("E22 Missing stored measurement",
                  svc.is_stale("unknown_sensor"))

        finally:
            db.close()



print("\n=== FINAL TEMPORAL REPORT ===")
print("TOTAL:", len(results))
print("PASS:", sum(results))
print("FAIL:", len(results)-sum(results))
print("CAMPAIGN COMPLETE")

sys.exit(0 if len(results) == 22 and all(results) else 1)