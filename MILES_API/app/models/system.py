"""Modèles de données pour l'état du système."""

from pydantic import BaseModel, Field


class SystemStatus(BaseModel):
    """État général du système."""

    status: str = Field(..., description="État global ('ok', 'degraded', 'error')")
    uptime_seconds: float = Field(..., description="Temps de fonctionnement en secondes")
    version: str = Field(..., description="Version de l'API")
    esp32_online: bool = Field(..., description="État de connexion à l'ESP32")
    esp32_error: str | None = Field(None, description="Dernière erreur ESP32, si présente")
    ia_available: bool = Field(False, description="Indique si le module IA est disponible")
    database_path: str = Field(..., description="Chemin de la base de données SQLite")
    database_accessible: bool = Field(True, description="Indique si la base est accessible")
