import os
import socket
import tempfile
import importlib.util
import json
import sqlite3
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

with tempfile.TemporaryDirectory(
    prefix="miles_m043_writes_"
) as temp:

    path = str(Path(temp) / "test.db")
    os.environ["MILES_DATABASE_PATH"] = path

    with patch.object(socket.socket, "connect", blocked), \
         patch.object(socket.socket, "connect_ex", blocked), \
         patch.object(socket, "create_connection", blocked):

        from app.config import settings
        from app.services.database import Database
        from app.services.sensor_service import SensorService
        from app.providers.base import SimulatedProvider
        from app.models.sensor import DataOrigin, SensorType

        assert Path(settings.MILES_DATABASE_PATH).resolve() == Path(path).resolve()

        spec = importlib.util.spec_from_file_location(
            "test_migration", Path("migrate_0.2.0.py")
        )

        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)

        database = Database(path)

        try:
            conn = database._get_connection()

            assert migration.migrate_v020(path)

            provider = SimulatedProvider()
            service = SensorService(provider, database)

            def count(sid):
                return conn.execute(
                    "SELECT COUNT(*) FROM sensor_readings WHERE sensor_id=?",
                    (sid,)
                ).fetchone()[0]

            def record(sid, value=25.0, unit="\u00b0C", **kwargs):
                return service.record_measurement(
                    sid, value, unit, **kwargs
                )

            def health(sid):
                return conn.execute(
                    "SELECT * FROM sensor_health WHERE sensor_id=?",
                    (sid,)
                ).fetchone()

            def create(sid, kind=SensorType.TEMPERATURE):
                provider.set_sensor_config(sid, type=kind)

            def write_basic():
                sid = "write_basic"
                create(sid)
                result = record(sid)
                assert result is not None, "Registration failed"
                assert count(sid) == 1, "Measurement not stored"

            def write_value():
                sid = "write_value"
                create(sid)
                record(sid, 23.75)
                last = service.get_last_measurement(sid)
                assert last is not None
                assert last["value"] == 23.75

            def write_origin():
                sid = "write_origin"
                create(sid)
                record(sid)
                last = service.get_last_measurement(sid)
                assert last is not None
                assert last["data_origin"] == "simulated"

            def spoof_origin():
                sid = "spoof_origin"
                create(sid)
                record(sid, data_origin=DataOrigin.REAL)
                last = service.get_last_measurement(sid)
                assert last is None or last["data_origin"] != "real"

            def write_metadata():
                sid = "write_metadata"
                create(sid)
                metadata = {"channel": 1, "test": True}
                record(sid, metadata=metadata)

                row = conn.execute(
                    "SELECT metadata_json FROM sensor_readings WHERE sensor_id=?",
                    (sid,)
                ).fetchone()

                assert row is not None
                assert json.loads(row[0]) == metadata

            def write_timestamp():
                sid = "write_timestamp"
                create(sid)
                record(sid)
                last = service.get_last_measurement(sid)
                stamp = datetime.fromisoformat(last["timestamp_utc"])
                assert stamp.utcoffset() == timedelta(0)

            def state_sync():
                sid = "state_sync"
                create(sid)
                record(sid, 37.5)
                state = service.get_sensor_state(sid)
                assert state.last_reading == 37.5

            def config_created():
                sid = "config_created"
                create(sid)
                record(sid, location="test_room")

                row = conn.execute(
                    "SELECT location FROM sensor_config WHERE sensor_id=?",
                    (sid,)
                ).fetchone()

                assert row is not None
                assert row[0] == "test_room"

            def health_created():
                sid = "health_created"
                create(sid)
                record(sid)
                row = health(sid)
                assert row is not None
                assert row["online"] == 1
                assert row["consecutive_failures"] == 0

            def second_measurement():
                sid = "second_measurement"
                create(sid)
                record(sid, 20.0)
                record(sid, 21.0)
                assert count(sid) == 2

            print("\n=== CAMPAIGN 1 - WRITES ===")

            for name, fn in [
                ("W01 Basic write", write_basic),
                ("W02 Exact value", write_value),
                ("W03 Simulated origin", write_origin),
                ("W04 Origin spoof protection", spoof_origin),
                ("W05 JSON metadata", write_metadata),
                ("W06 UTC timestamp", write_timestamp),
                ("W07 Provider synchronization", state_sync),
                ("W08 Configuration creation", config_created),
                ("W09 Health creation", health_created),
                ("W10 Second measurement", second_measurement)
            ]:
                check(name, fn)

            print("\n=== CAMPAIGN 2 - INVALID DATA ===")

            def reject_value(sid, value, unit="\u00b0C"):
                create(sid)

                result = record(sid, value, unit)

                if result is not None:
                    last = service.get_last_measurement(sid)
                    assert last is not None
                    assert last["data_validity"] != "valid"

            invalid = [
                ("V01 NaN", float("nan")),
                ("V02 Infinity", float("inf")),
                ("V03 Negative infinity", float("-inf")),
                ("V04 Boolean", True),
                ("V05 Invalid string", "invalid"),
                ("V06 Null", None)
            ]

            for name, value in invalid:
                check(
                    name,
                    lambda n=name, v=value:
                        reject_value(n[:3], v)
                )

            check(
                "V07 Unknown unit",
                lambda: reject_value("bad_unit", 25, "unknown")
            )

            check(
                "V08 Incompatible unit",
                lambda: reject_value("bad_type", 25, "Pa")
            )

            print("\n=== CAMPAIGN 3 - HEALTH AND CONSISTENCY ===")

            def single_failure():
                sid = "single_failure"
                create(sid)
                record(sid, 25.0, "unknown")
                row = health(sid)

                if row is not None:
                    assert row["consecutive_failures"] == 1

            def recovery():
                sid = "recovery"
                create(sid)
                record(sid, 25.0, "unknown")
                record(sid, 26.0)
                row = health(sid)
                assert row is not None
                assert row["consecutive_failures"] == 0
                assert row["online"] == 1

            def rollback():
                sid = "rollback_test"
                create(sid)

                conn.execute("""
                    CREATE TRIGGER reject_test_insert
                    BEFORE INSERT ON sensor_config
                    WHEN NEW.sensor_id = 'rollback_test'
                    BEGIN
                        SELECT RAISE(ABORT, 'Injected failure');
                    END
                """)
                conn.commit()

                try:
                    record(sid)
                    assert count(sid) == 0, "Partial write detected"
                    assert not conn.in_transaction, "Transaction left open"
                finally:
                    conn.rollback()
                    conn.execute(
                        "DROP TRIGGER IF EXISTS reject_test_insert"
                    )
                    conn.commit()

            def duplicate_exact():
                sid = "duplicate_test"
                create(sid)
                record(sid, 20.0)

                last = service.get_last_measurement(sid)
                assert last is not None

                stamp = datetime.fromisoformat(
                    last["timestamp_utc"]
                )

                assert service.is_duplicate(
                    sid, 20.0, "\u00b0C", stamp
                )

            def stale_fresh():
                sid = "fresh_test"
                create(sid)
                record(sid)
                assert not service.is_stale(sid)

            def stale_unknown():
                assert service.is_stale("missing_sensor")

            def persistent_reading():
                sid = "persistent_test"
                create(sid)
                record(sid, 42.0)

                other = Database(path)
                try:
                    other_service = SensorService(
                        SimulatedProvider(), other
                    )
                    last = other_service.get_last_measurement(sid)
                    assert last is not None
                    assert last["value"] == 42.0
                finally:
                    other.close()

            def persistent_inventory():
                sid = "persistent_inventory"
                create(sid)
                record(sid)

                other = Database(path)
                try:
                    other_service = SensorService(
                        SimulatedProvider(), other
                    )
                    assert sid in other_service.get_all_sensor_states()
                finally:
                    other.close()

            for name, fn in [
                ("H01 Single failure count", single_failure),
                ("H02 Recovery", recovery),
                ("H03 Transaction rollback", rollback),
                ("H04 Exact duplicate detection", duplicate_exact),
                ("H05 Fresh measurement", stale_fresh),
                ("H06 Missing measurement stale", stale_unknown),
                ("H07 Persistent measurements", persistent_reading),
                ("H08 Persistent inventory", persistent_inventory)
            ]:
                check(name, fn)

            print("\n=== CAMPAIGN 4 - SQLITE ===")

            check("D01 Integrity", lambda: require(
                conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
                "Integrity failure"
            ))

            check("D02 Foreign key consistency", lambda: require(
                conn.execute("PRAGMA foreign_key_check").fetchall() == [],
                "Foreign key violations"
            ))

            check("D03 Foreign key enforcement", lambda: require(
                conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1,
                "Foreign keys disabled"
            ))

            check("D04 Migration idempotence", lambda: require(
                migration.migrate_v020(path),
                "Second migration failed"
            ))

        finally:
            database.close()

passed = sum(ok for _, ok, _ in results)

print("\n" + "=" * 60)
print("FINAL WRITE REPORT")
print("=" * 60)
print("TOTAL:", len(results))
print("PASS:", passed)
print("FAIL:", len(results)-passed)
print("SUCCESS RATE:", round(100*passed/len(results), 2), "%")
print("DURATION:", round(perf_counter()-started, 3), "seconds")

print("\n=== FAILURES TO CORRECT ===")

for name, ok, error in results:
    if not ok:
        print(name, ":", error)

print("CAMPAIGN COMPLETE")
