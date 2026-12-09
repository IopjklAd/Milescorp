"""Route de santé de l'API MILES.

La route GET /api/v1/health permet de vérifier que l'API fonctionne,
même lorsque l'ESP32 est inaccessible.
"""

import time

from fastapi import APIRouter
from app.config import settings, START_TIME
from app.models.responses import HealthResponse
from app.services.device_monitor import esp32_monitor

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["health"],
    summary="Santé de l'API",
    description="Vérifie que l'API fonctionne, même si l'ESP32 est inaccessible.",
)
async def health() -> HealthResponse:
    """Retourne l'état de santé de l'API.

    L'API est considérée comme opérationnelle même si l'ESP32 est
    inaccessible. L'état de l'ESP32 est indiqué séparément.
    """
    uptime = time.monotonic() - START_TIME

    return HealthResponse(
        status="ok",
        service="MILES_API",
        version=settings.MILES_API_VERSION,
        uptime_seconds=uptime,
        esp32_online=esp32_monitor.is_available,
        esp32_error=esp32_monitor.last_error,
        ia_available=False,
    )