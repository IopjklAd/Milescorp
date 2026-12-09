import os
import sqlite3
from contextlib import contextmanager, closing

@contextmanager
def managed_connect(*args, **kwargs):
    with closing(sqlite3.connect(*args, **kwargs)) as conn:
        with conn:
            yield conn

import tempfile
import importlib.util
import socket
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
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
    prefix="miles_m043_robustness_"
) as temp:

    root = Path(temp)
    os.environ["MILES_DATABASE_PATH"] = str(root / "isolated.db")

    with patch.object(socket.socket, "connect", blocked), \
         patch.object(socket.socket, "connect_ex", blocked), \
         patch.object(socket, "create_connection", blocked):

        from app.config import settings
        from app.services.database import Database

        assert Path(settings.MILES_DATABASE_PATH).resolve() == (
            root / "isolated.db"
        ).resolve()

        spec = importlib.util.spec_from_file_location(
            "test_migration", Path("migrate_0.2.0.py")
        )

        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)

        def tables(conn):
            return {
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }

        required_tables = {
            "system_events",
            "esp32_state_changes",
            "communication_errors",
            "sensor_config",
            "sensor_readings",
            "sensor_health"
        }

        print("\n=== CAMPAIGN 1 - AUTOMATIC INITIALIZATION ===")

        fresh = Database(str(root / "fresh.db"))

        try:
            conn = fresh._get_connection()

            check("I01 Database creation", lambda: require(
                (root / "fresh.db").exists(),
                "Database not created"
            ))

            check("I02 System tables", lambda: require(
                required_tables.intersection({
                    "system_events",
                    "esp32_state_changes",
                    "communication_errors"
                }).issubset(tables(conn)),
                "Missing system tables"
            ))

            check("I03 Automatic sensor schema", lambda: require(
                required_tables.issubset(tables(conn)),
                "Sensor tables not created automatically"
            ))

            check("I04 Automatic schema version", lambda: require(
                conn.execute("PRAGMA user_version").fetchone()[0] == 2,
                "Schema version not initialized"
            ))

            check("I05 Foreign keys", lambda: require(
                conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1,
                "Foreign keys disabled"
            ))

        finally:
            fresh.close()

        print("\n=== CAMPAIGN 2 - LEGACY MIGRATION ===")

        legacy_path = str(root / "legacy.db")

        with managed_connect(legacy_path) as old:
            old.execute("""
                CREATE TABLE system_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT
                )
            """)

            old.execute("""
                INSERT INTO system_events
                (timestamp,event_type,message)
                VALUES ('2026-01-01T00:00:00+00:00',
                        'test','legacy_data')
            """)

            old.execute("PRAGMA user_version = 1")

        legacy = Database(legacy_path)

        try:
            conn = legacy._get_connection()

            check("M01 Automatic legacy upgrade", lambda: require(
                conn.execute("PRAGMA user_version").fetchone()[0] == 2,
                "Legacy schema not upgraded automatically"
            ))

            check("M02 Legacy data preserved", lambda: require(
                conn.execute(
                    "SELECT message FROM system_events WHERE id=1"
                ).fetchone()[0] == "legacy_data",
                "Legacy data lost"
            ))

            check("M03 Manual migration", lambda: require(
                migration.migrate_v020(legacy_path),
                "Migration failed"
            ))

            check("M04 Complete schema", lambda: require(
                required_tables.issubset(tables(conn)),
                "Incomplete schema"
            ))

            check("M05 Migration idempotence", lambda: require(
                migration.migrate_v020(legacy_path),
                "Repeated migration failed"
            ))

            check("M06 Data preserved after repeat", lambda: require(
                conn.execute(
                    "SELECT COUNT(*) FROM system_events"
                ).fetchone()[0] == 1,
                "Legacy data modified"
            ))

            check("M07 SQLite integrity", lambda: require(
                conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
                "Integrity failure"
            ))

        finally:
            legacy.close()

        print("\n=== CAMPAIGN 3 - CONCURRENCY ===")

        concurrent_path = str(root / "concurrent.db")

        database = Database(concurrent_path)

        try:
            conn = database._get_connection()

            def worker(i):
                database.log_event(
                    "concurrency_test", str(i)
                )

            def shared_database():
                with ThreadPoolExecutor(max_workers=4) as pool:
                    list(pool.map(worker, range(100)))

                count = conn.execute("""
                    SELECT COUNT(*) FROM system_events
                    WHERE event_type='concurrency_test'
                """).fetchone()[0]

                assert count == 100, f"Stored {count}/100 events"

            check("C01 Shared database 100 writes", shared_database)

            def independent_worker(i):
                local = Database(concurrent_path)

                try:
                    local.log_event("independent_test", str(i))
                finally:
                    local.close()

            def independent_connections():
                with ThreadPoolExecutor(max_workers=4) as pool:
                    list(pool.map(independent_worker, range(100)))

                count = conn.execute("""
                    SELECT COUNT(*) FROM system_events
                    WHERE event_type='independent_test'
                """).fetchone()[0]

                assert count == 100, f"Stored {count}/100 events"

            check("C02 Independent connections 100 writes",
                  independent_connections)

            check("C03 Integrity after concurrency", lambda: require(
                conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
                "Database integrity failure"
            ))

            check("C04 No pending transaction", lambda: require(
                not conn.in_transaction,
                "Transaction still open"
            ))

        finally:
            database.close()

        print("\n=== CAMPAIGN 4 - MIGRATION SAFETY ===")

        def newer_version():
            path = str(root / "newer.db")

            with managed_connect(path) as con:
                con.execute("PRAGMA user_version = 99")

            migration.migrate_v020(path)

            with managed_connect(path) as con:
                version = con.execute(
                    "PRAGMA user_version"
                ).fetchone()[0]

                assert version == 99, "Newer schema downgraded"

        def migration_rollback():
            path = str(root / "broken_schema.db")

            with managed_connect(path) as con:
                con.execute(
                    "CREATE TABLE sensor_readings (id INTEGER PRIMARY KEY)"
                )
                con.execute("PRAGMA user_version = 1")

            result = migration.migrate_v020(path)

            assert result is False, "Broken schema accepted"

            with managed_connect(path) as con:
                assert con.execute(
                    "PRAGMA user_version"
                ).fetchone()[0] == 1

                assert "sensor_config" not in tables(con)
                assert "sensor_health" not in tables(con)

        def reopening():
            instance = Database(concurrent_path)

            try:
                first = instance._get_connection()
                instance.close()
                second = instance._get_connection()

                assert second is not first
                assert second.execute("SELECT 1").fetchone()[0] == 1
            finally:
                instance.close()

        def invalid_path():
            invalid = root / "not_a_directory"
            invalid.write_text("test", encoding="utf-8")

            result = migration.migrate_v020(
                str(invalid / "database.db")
            )

            assert result is False

        check("S01 Newer schema protection", newer_version)
        check("S02 Failed migration rollback", migration_rollback)
        check("S03 Database reopening", reopening)
        check("S04 Invalid path handling", invalid_path)

passed = sum(ok for _, ok, _ in results)

print("\n=== FINAL ROBUSTNESS REPORT ===")
print("TOTAL:", len(results))
print("PASS:", passed)
print("FAIL:", len(results)-passed)
print("DURATION:", round(perf_counter()-started, 3), "seconds")

print("\n=== FAILURES TO CORRECT ===")

for name, ok, error in results:
    if not ok:
        print(name, ":", error)

print("CAMPAIGN COMPLETE")
