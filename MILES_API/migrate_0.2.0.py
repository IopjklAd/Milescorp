"""Migration SQLite MILES_API v0.1.1 → v0.2.0.

Ajoute les tables nécessaires au stockage des données capteurs
tout en conservant les données existantes dans system_events,
esp32_state_changes et communication_errors.

Usage:
    python migrate_0.2.0.py

Ou directement via le gestionnaire de base de données :
    from app.services.database import Database
    db = Database("./data/miles.db")
    db._init_schema_v020()  # Nouveau schéma
"""

import sqlite3
import os
from datetime import datetime


def migrate_v020(db_path: str) -> bool:
    """Effectue la migration du schéma v0.1.1 vers v0.2.0.
    
    Args:
        db_path: Chemin vers le fichier de base de données SQLite.
        
    Returns:
        True si la migration a réussi, False en cas d'erreur.
    """
    try:
        # S'assurer que le répertoire existe
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Vérifier la version actuelle (s'il y en a une)
        cursor.execute("PRAGMA user_version")
        current_version = cursor.fetchone()[0]
        print(f"Version actuelle de la base: {current_version}")
        
        # Nouvelles tables pour v0.2.0
        
        # --- Table sensor_readings ---
        # Historique des mesures capteurs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                sensor_id TEXT NOT NULL,
                value REAL NOT NULL,
                unit TEXT NOT NULL,
                metadata_json TEXT,
                data_origin TEXT NOT NULL DEFAULT 'real',
                data_validity TEXT NOT NULL DEFAULT 'valid',
                FOREIGN KEY (sensor_id) REFERENCES sensor_config(sensor_id)
            )
        """)
        print("Table 'sensor_readings' créée avec succès.")
        
        # Création d'index pour les performances de requête
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_id 
            ON sensor_readings(sensor_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sensor_readings_timestamp 
            ON sensor_readings(timestamp)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sensor_readings_origin 
            ON sensor_readings(data_origin)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sensor_readings_validity 
            ON sensor_readings(data_validity)
        """)
        print("Index sur sensor_readings créés avec succès.")
        
        # --- Table sensor_config ---
        # Configuration des capteurs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT UNIQUE NOT NULL,
                location TEXT,
                unit TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                schema_version TEXT DEFAULT 'v1.1',
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)
        print("Table 'sensor_config' créée avec succès.")
        
        # --- Table sensor_health ---
        # État de santé des capteurs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_health (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT UNIQUE NOT NULL,
                online BOOLEAN DEFAULT 1,
                last_seen TEXT NOT NULL,
                rssi INTEGER,
                consecutive_failures INTEGER DEFAULT 0,
                data_origin TEXT NOT NULL DEFAULT 'real',
                data_validity TEXT NOT NULL DEFAULT 'valid',
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)
        print("Table 'sensor_health' créée avec succès.")
        
        # Mettre à jour la version de la base
        cursor.execute("PRAGMA user_version = 2")
        
        # Valider les changements
        conn.commit()
        
        # Vérifier l'intégrité
        cursor.execute("PRAGMA integrity_check")
        integrity = cursor.fetchone()[0]
        print(f"Vérification d'intégrité: {integrity}")
        
        conn.close()
        
        print("\nMigration v0.2.0 terminée avec succès!")
        return True
        
    except Exception as e:
        print(f"Erreur lors de la migration: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    db_path = r"./data/miles.db"
    success = migrate_v020(db_path)
    exit(0 if success else 1)