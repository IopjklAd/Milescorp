"""Routes du fournisseur ESP32 pour l'API MILES.

Fournit les routes suivantes :
- GET /api/v1/esp32/health : Santé du fournisseur ESP32
- GET /api/v1/esp32/status : État détaillé de l'ESP32
- GET /api/v1/esp32/ping : Mesure de latence HTTP
- POST /api/v1/esp32/echo : Échange JSON
- GET /api/v1/esp32/telemetry : Télémétrie disponible
"""

from fastapi import APIRouter, HTTPException
from app.models.esp32 import (
    ESP32Health,
    ESP32Status,
    ESP32Telemetry,
    EchoRequest,
    ESP32EchoResponse,
)
from app.services.device_monitor import esp32_monitor
from app.services.esp32_client import esp32_client

router = APIRouter()


@router.get(
    "/health",
    response_model=ESP32Health,
    tags=["esp32"],
    summary="Santé du fournisseur ESP32",
    description="Vérifie que l'ESP32 est joignable sur le réseau local.",
)
async def esp32_health() -> ESP32Health:
    """Vérifie la disponibilité du fournisseur ESP32."""
    result = await esp32_client.health()
    return ESP32Health(
        online=result.get("online", False),
        ip=result.get("ip", ""),
        port=result.get("port", 0),
        latency_ms=result.get("latency_ms"),
        last_error=result.get("last_error"),
        firmware_version=result.get("firmware_version"),
    )


@router.get(
    "/status",
    response_model=ESP32Status,
    tags=["esp32"],
    summary="État détaillé de l'ESP32",
    description="Retourne les informations détaillées de l'ESP32.",
)
async def esp32_status() -> ESP32Status:
    """Retourne l'état détaillé de l'ESP32."""
    result = await esp32_client.status()
    return ESP32Status(
        online=result.get("online"),
        device_id=result.get("device_id"),
        firmware=result.get("firmware"),
        chip=result.get("chip"),
        chip_cores=result.get("chip_cores"),
        chip_revision=result.get("chip_revision"),
        wifi_status=result.get("wifi_status"),
        ip=result.get("ip"),
        gateway=result.get("gateway"),
        subnet_mask=result.get("subnet_mask"),
        mac_address=result.get("mac_address"),
        rssi=result.get("rssi"),
        wifi_channel=result.get("wifi_channel"),
        uptime_ms=result.get("uptime_ms"),
        uptime=result.get("uptime"),
        connect_time_ms=result.get("connect_time_ms"),
        free_heap=result.get("free_heap"),
        request_count=result.get("request_count"),
        reconnect_count=result.get("reconnect_count"),
        reconnect_attempts=result.get("reconnect_attempts"),
    )


@router.get(
    "/ping",
    tags=["esp32"],
    summary="Mesure de latence HTTP",
    description="Mesure le temps aller-retour HTTP vers l'ESP32.",
)
async def esp32_ping():
    """Mesure la latence HTTP vers l'ESP32."""
    result = await esp32_client.ping()
    return {
        "online": result.get("online", False),
        "latency_ms": result.get("latency_ms"),
        "error": result.get("error"),
        "data": result.get("data"),
    }


@router.post(
    "/echo",
    response_model=ESP32EchoResponse,
    tags=["esp32"],
    summary="Test d'écho JSON",
    description="Envoie un message JSON à l'ESP32 et vérifie la réponse.",
)
async def esp32_echo(request: EchoRequest) -> ESP32EchoResponse:
    """Envoie un message JSON à l'ESP32 et vérifie la réponse."""
    result = await esp32_client.echo(payload=request.model_dump())
    return ESP32EchoResponse(
        success=result.get("success", False),
        latency_ms=result.get("latency_ms"),
        sent=result.get("sent"),
        received=result.get("received"),
        verified=result.get("verified", False),
        error=result.get("error"),
    )


@router.get(
    "/telemetry",
    response_model=ESP32Telemetry,
    tags=["esp32"],
    summary="Télémétrie du fournisseur ESP32",
    description="Retourne les données de télémétrie de l'ESP32.",
)
async def esp32_telemetry() -> ESP32Telemetry:
    """Retourne les données de télémétrie de l'ESP32."""
    result = await esp32_client.telemetry()
    return ESP32Telemetry(
        telemetry=result.get("telemetry", "offline"),
        counter=result.get("counter", 0),
        wifi_status=result.get("wifi_status"),
        ip=result.get("ip"),
        rssi=result.get("rssi"),
        wifi_channel=result.get("wifi_channel"),
        uptime_ms=result.get("uptime_ms"),
        uptime=result.get("uptime"),
        free_heap=result.get("free_heap"),
        simulated=result.get("simulated", True),
    )
