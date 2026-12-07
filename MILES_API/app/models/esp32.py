"""Modèles de données pour le fournisseur ESP32."""

from pydantic import BaseModel, Field


class ESP32Health(BaseModel):
    """Réponse de la route /api/v1/esp32/health."""

    online: bool = Field(..., description="Indique si l'ESP32 est joignable")
    ip: str = Field(..., description="Adresse IP de l'ESP32")
    port: int = Field(..., description="Port HTTP de l'ESP32")
    latency_ms: float | None = Field(None, description="Latence de la dernière requête en ms")
    last_error: str | None = Field(None, description="Dernière erreur, si présente")
    firmware_version: str | None = Field(None, description="Version du firmware, si connue")


class ESP32Status(BaseModel):
    """Réponse de la route /api/v1/esp32/status."""

    online: bool = Field(False, description="Indique si l'ESP32 est joignable")
    device_id: str | None = Field(None, description="Identifiant unique (adresse MAC)")
    firmware: str | None = Field(None, description="Nom et version du firmware")
    chip: str | None = Field(None, description="Modèle du processeur")
    chip_cores: int | None = Field(None, description="Nombre de cœurs")
    chip_revision: int | None = Field(None, description="Révision du processeur")
    wifi_status: str | None = Field(None, description="État de la connexion Wi-Fi")
    ip: str | None = Field(None, description="Adresse IP locale")
    gateway: str | None = Field(None, description="Passerelle réseau")
    subnet_mask: str | None = Field(None, description="Masque de sous-réseau")
    mac_address: str | None = Field(None, description="Adresse MAC Wi-Fi")
    rssi: int | None = Field(None, description="Puissance du signal en dBm")
    wifi_channel: int | None = Field(None, description="Canal Wi-Fi")
    uptime_ms: int | None = Field(None, description="Temps de fonctionnement en ms")
    uptime: str | None = Field(None, description="Temps de fonctionnement formaté")
    connect_time_ms: int | None = Field(None, description="Durée de la connexion en ms")
    free_heap: int | None = Field(None, description="Mémoire RAM libre en octets")
    request_count: int | None = Field(None, description="Nombre de requêtes HTTP traitées")
    reconnect_count: int | None = Field(None, description="Nombre de reconnexions réussies")
    reconnect_attempts: int | None = Field(None, description="Nombre de tentatives de reconnexion")


class ESP32Telemetry(BaseModel):
    """Réponse de la route /api/v1/esp32/telemetry."""

    telemetry: str | None = "offline"
    counter: int | None = 0
    wifi_status: str | None = None
    ip: str | None = None
    rssi: int | None = None
    wifi_channel: int | None = None
    uptime_ms: int | None = None
    uptime: str | None = None
    free_heap: int | None = None
    simulated: bool | None = False


class ESP32ProviderStatus(BaseModel):
    """Résumé de l'état du fournisseur ESP32 pour le statut système."""

    online: bool = Field(..., description="Indique si l'ESP32 est joignable")
    ip: str = Field(..., description="Adresse IP")
    rssi: int | None = Field(None, description="Puissance du signal en dBm")
    uptime_ms: int | None = Field(None, description="Temps de fonctionnement en ms")
    free_heap: int | None = Field(None, description="Mémoire RAM libre en octets")
    request_count: int | None = Field(None, description="Nombre de requêtes traitées")
    reconnect_count: int | None = Field(None, description="Nombre de reconnexions réussies")


class EchoRequest(BaseModel):
    """Corps de requête pour POST /api/v1/esp32/echo."""

    source: str = Field(..., description="Identifiant de l'expéditeur")
    destination: str = Field(..., description="Identifiant du destinataire")
    message: str = Field(..., description="Contenu du message")
    value: int | None = Field(None, description="Valeur numérique optionnelle")
    test: bool | None = Field(None, description="Indicateur de test")


class ESP32EchoResponse(BaseModel):
    """Réponse de la route /api/v1/esp32/echo."""

    success: bool = Field(..., description="Indique si l'écho a réussi")
    latency_ms: float = Field(..., description="Latence de la requête en millisecondes")
    sent: dict | None = Field(None, description="Données envoyées")
    received: dict | None = Field(None, description="Données reçues")
    verified: bool = Field(False, description="Indique si les données reçues correspondent aux données envoyées")
    error: str | None = Field(None, description="Message d'erreur, si présent")
