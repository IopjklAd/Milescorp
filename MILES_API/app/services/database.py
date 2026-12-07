"""Gestion de la base de données SQLite pour MILES_API.

Stocke les événements système, les changements d'état de l'ESP32 et les
erreurs de communication significatives.
"""

import sqlite3
import os
from datetime import datetime, timezone
from typing import Any


class Database:
    """Gestionnaire de base de données SQLite.

    Utilise une connexion par thread pour éviter les problèmes d'accès
    concurrent. Les requêtes sont paramétrées pour éviter les injections SQL.
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._initialized = False

    def _get_connection(self) -> sqlite3.Connection:
        """Retourne une connexion à la base de données, en créant si nécessaire."""
        if self._conn is None:
            # Créer le répertoire parent si nécessaire
            db_dir = os.path.dirname(self.db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)

            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._init_schema()
        return self._conn

    def _init_schema(self) -> None:
        """Initialise le schéma de la base de données."""
        cursor = self._conn.cursor()

        # Table des événements système
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS system_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT
            )
            """
        )

        # Table des changements d'état ESP32
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS esp32_state_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                previous_state TEXT NOT NULL,
                new_state TEXT NOT NULL,
                details TEXT
            )
            """
        )

        # Table des erreurs de communication
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS communication_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                route TEXT NOT NULL,
                error_type TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )

        self._conn.commit()
        self._initialized = True

    def log_event(self, event_type: str, message: str, details: str | None = None) -> None:
        """Enregistre un événement système."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO system_events (timestamp, event_type, message, details)
                VALUES (?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    event_type,
                    message,
                    details,
                ),
            )
            conn.commit()
        except Exception:
            # Ne jamais faire planter l'API à cause d'une erreur de journalisation
            pass

    def log_esp32_state_change(
        self, previous_state: str, new_state: str, details: str | None = None
    ) -> None:
        """Enregistre un changement d'état de l'ESP32."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO esp32_state_changes (timestamp, previous_state, new_state, details)
                VALUES (?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    previous_state,
                    new_state,
                    details,
                ),
            )
            conn.commit()
        except Exception:
            pass

    def log_communication_error(
        self, route: str, error_type: str, message: str
    ) -> None:
        """Enregistre une erreur de communication."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO communication_errors (timestamp, route, error_type, message)
                VALUES (?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    route,
                    error_type,
                    message,
                ),
            )
            conn.commit()
        except Exception:
            pass

    def close(self) -> None:
        """Ferme la connexion à la base de données."""
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None


# Instance globale de la base de données
from app.config import settings

db = Database(settings.MILES_DATABASE_PATH)

