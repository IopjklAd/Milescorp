"""Gestion de la base de données SQLite pour MILES_API.

Stocke les événements système, les changements d'état de l'ESP32 et les
erreurs de communication significatives.
"""

import sqlite3
import threading
import logging
from app.services.schema import initialize_schema
import os
from datetime import datetime, timezone
from typing import Any


class Database:
    """Gestionnaire de base de données SQLite.

    Utilise une connexion par thread pour éviter les problèmes d'accès
    concurrent. Les requêtes sont paramétrées pour éviter les injections SQL.
    """

    def __init__(self, db_path: str, *, connector=False):
        self.connector = connector

        self.db_path = db_path
        self._connections = {}
        self._lock = threading.RLock()
        self._initialized = False

    @property
    def _conn(self):
        return self._connections.get(
            threading.current_thread()
        )

    def _get_connection(self):

        thread = threading.current_thread()

        with self._lock:

            conn = self._connections.get(thread)

            if conn is not None:
                return conn

            directory = os.path.dirname(self.db_path)

            if directory:
                os.makedirs(directory, exist_ok=True)

            conn = sqlite3.connect(
                self.db_path,
                timeout=10,
                check_same_thread=False
            )

            try:
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("PRAGMA busy_timeout = 500" if self.connector else "PRAGMA busy_timeout = 10000")

                conn.execute("PRAGMA synchronous = FULL")

                if not self._initialized:
                    initialize_schema(conn, connector=self.connector)

                    mode = conn.execute(
                        "PRAGMA journal_mode = WAL"
                    ).fetchone()[0]

                    if mode.lower() != "wal":
                        raise RuntimeError(
                            f"Unable to enable SQLite WAL: {mode}"
                        )

                    self._initialized = True

                self._connections[thread] = conn

                return conn

            except Exception:
                conn.close()
                raise

    def _init_schema(self):
        initialize_schema(self._get_connection())

    def _write_log(self, sql, params):

        try:
            conn = self._get_connection()

            if conn.in_transaction:
                raise RuntimeError(
                    "Unexpected active transaction"
                )

            with conn:
                conn.execute(sql, params)

        except Exception:
            logging.getLogger(
                "miles.database"
            ).exception("Database logging failed")

    def log_event(
        self, event_type: str, message: str,
        details: str | None = None
    ) -> None:

        self._write_log(
            """INSERT INTO system_events
               (timestamp, event_type, message, details)
               VALUES (?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                event_type, message, details
            )
        )

    def log_esp32_state_change(
        self, previous_state: str, new_state: str,
        details: str | None = None
    ) -> None:

        self._write_log(
            """INSERT INTO esp32_state_changes
               (timestamp, previous_state, new_state, details)
               VALUES (?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                previous_state, new_state, details
            )
        )

    def log_communication_error(
        self, route: str, error_type: str, message: str
    ) -> None:

        self._write_log(
            """INSERT INTO communication_errors
               (timestamp, route, error_type, message)
               VALUES (?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                route, error_type, message
            )
        )

    def close(self):
        """Close connections after workers have stopped."""

        with self._lock:

            for conn in self._connections.values():
                conn.close()

            self._connections.clear()
            self._initialized = False


from app.config import settings

db = Database(settings.MILES_DATABASE_PATH, connector=settings.MILES_ESP32_SENSORS_ENABLED)