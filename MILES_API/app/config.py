"""Configuration de MILES_API via variables d'environnement.

Toutes les variables sont lues depuis le fichier .env ou l'environnement
du processus. Les valeurs par défaut sont conçues pour un développement
local sur localhost.
"""

import time
from pydantic_settings import BaseSettings, SettingsConfigDict


# Temps de démarrage de l'API (défini au premier import du module config)
START_TIME = time.monotonic()


class Settings(BaseSettings):
    """Configuration de MILES_API.

    Les variables peuvent être surchargées par un fichier .env ou par
    l'environnement du processus.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Fournisseur IA ---
    MILES_PROVIDER: str = "remote"
    MILES_REMOTE_BASE_URL: str = "http://localhost:8000"
    MILES_REMOTE_MODEL: str = "miles-default"
    MILES_REMOTE_TIMEOUT: int = 30
    MILES_REMOTE_API_KEY: str | None = None

    # --- Configuration fournisseur local ---
    MILES_LOCAL_BASE_URL: str = "http://localhost:11434"
    MILES_LOCAL_MODEL: str = "miles-local"
    MILES_LOCAL_TIMEOUT: int = 60
    MILES_LOCAL_API_KEY: str | None = None

    # --- Configuration API MILES ---
    MILES_API_HOST: str = "127.0.0.1"
    MILES_API_PORT: int = 8000
    MILES_API_VERSION: str = "0.1.1"
    MILES_ENV: str = "development"

    # --- Configuration ESP32 (firmware MILES_WIFI_TEST) ---
    ESP32_HOST: str = "192.168.1.90"
    ESP32_PORT: int = 80
    ESP32_TIMEOUT_SECONDS: int = 3
    ESP32_POLL_INTERVAL_SECONDS: int = 5

    # --- Base de données SQLite ---
    MILES_DATABASE_PATH: str = "./data/miles.db"

    # --- Journaux ---
    MILES_LOG_LEVEL: str = "INFO"
    MILES_LOG_PATH: str = "./logs/miles.log"

    # --- Sécurité ---
    MILES_CORS_ORIGINS: str = "http://127.0.0.1:8000,http://localhost:8000"


settings = Settings()
