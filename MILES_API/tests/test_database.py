"""Tests de la base de données SQLite.

Vérifie que la base de données s'initialise correctement, que les
événements peuvent être enregistrés et lus, et que la connexion est
correctement fermée.
"""

import os
import tempfile
import pytest
from app.services.database import Database


@pytest.fixture
def temp_db_path(tmp_path):
    """Crée un chemin de base de données temporaire."""
    return os.path.join(tmp_path, "test_miles.db")


def test_database_creation(temp_db_path):
    """La base de données doit être créée automatiquement."""
    db = Database(db_path=temp_db_path)
    assert db._get_connection() is not None
    db.close()

    # Le fichier doit exister après création
    assert os.path.exists(temp_db_path)


def test_log_event(temp_db_path):
    """Un événement doit pouvoir être enregistré et lu."""
    db = Database(db_path=temp_db_path)
    db.log_event("test_event", "Message de test", "détails de test")
    db.close()

    # Vérifier que l'événement a été enregistré
    db2 = Database(db_path=temp_db_path)
    conn = db2._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM system_events")
    count = cursor.fetchone()[0]
    assert count == 1
    db2.close()


def test_log_esp32_state_change(temp_db_path):
    """Un changement d'état ESP32 doit être enregistré."""
    db = Database(db_path=temp_db_path)
    db.log_esp32_state_change("offline", "online", "Reconnexion réussie")
    db.close()

    db2 = Database(db_path=temp_db_path)
    conn = db2._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM esp32_state_changes")
    count = cursor.fetchone()[0]
    assert count == 1
    db2.close()


def test_log_communication_error(temp_db_path):
    """Une erreur de communication doit être enregistrée."""
    db = Database(db_path=temp_db_path)
    db.log_communication_error("/api/echo", "timeout", "Délai dépassé")
    db.close()

    db2 = Database(db_path=temp_db_path)
    conn = db2._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM communication_errors")
    count = cursor.fetchone()[0]
    assert count == 1
    db2.close()


def test_close_database(temp_db_path):
    """La fermeture de la base de données ne doit pas lever d'erreur."""
    db = Database(db_path=temp_db_path)
    db.close()
    db.close()  # Appeler deux fois ne doit pas lever d'erreur
    assert db._conn is None


def test_database_persistence(temp_db_path):
    """Les données doivent persister entre deux connexions."""
    db = Database(db_path=temp_db_path)
    db.log_event("test_persist", "Premier événement")
    db.close()

    db2 = Database(db_path=temp_db_path)
    conn = db2._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM system_events WHERE message = 'Premier événement'")
    count = cursor.fetchone()[0]
    assert count == 1
    db2.close()



def test_database_isolation_main_db(temp_db_path):
    reference_path = os.path.join(
        os.path.dirname(temp_db_path),
        "reference.db"
    )

    reference = Database(reference_path)
    isolated = Database(temp_db_path)

    try:
        reference.log_event(
            "reference", "Original data"
        )

        isolated.log_event(
            "isolation_test", "Test isolation"
        )

        ref_conn = reference._get_connection()
        iso_conn = isolated._get_connection()

        assert ref_conn.execute(
            "SELECT COUNT(*) FROM system_events "
            "WHERE event_type = 'isolation_test'"
        ).fetchone()[0] == 0

        assert ref_conn.execute(
            "SELECT COUNT(*) FROM system_events "
            "WHERE event_type = 'reference'"
        ).fetchone()[0] == 1

        assert iso_conn.execute(
            "SELECT COUNT(*) FROM system_events "
            "WHERE event_type = 'isolation_test'"
        ).fetchone()[0] == 1

    finally:
        reference.close()
        isolated.close()
