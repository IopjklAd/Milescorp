"""Modèles de réponses standard pour l'API MILES."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Réponse de la route /api/v1/health."""

    status: str = Field(..., description="État du service ('ok' ou 'degraded')")
    service: str = Field(..., description="Nom du service")
    version: str = Field(..., description="Version du service")
    uptime_seconds: float = Field(..., description="Temps de fonctionnement en secondes")
    esp32_online: bool = Field(..., description="État de connexion à l'ESP32")
    esp32_error: str | None = Field(None, description="Dernière erreur ESP32, si présente")
    ia_available: bool = Field(False, description="Indique si le module IA est disponible")


class ErrorResponse(BaseModel):
    """Réponse d'erreur standard."""

    error: str = Field(..., description="Type d'erreur")
    message: str = Field(..., description="Message descriptif")
    detail: str | None = Field(None, description="Détail technique optionnel")


class EchoResponse(BaseModel):
    """Réponse de la route /api/v1/esp32/echo."""

    success: bool = Field(..., description="Indique si l'écho a réussi")
    latency_ms: float = Field(..., description="Latence de la requête en millisecondes")
    sent: dict | None = Field(None, description="Données envoyées")
    received: dict | None = Field(None, description="Données reçues")
    verified: bool = Field(False, description="Indique si les données reçues correspondent aux données envoyées")
    error: str | None = Field(None, description="Message d'erreur, si présent")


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
