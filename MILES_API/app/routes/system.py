"""Route de statut système pour l'API MILES.

Fournit GET /api/v1/system/status qui retourne l'état global
de l'application, y compris l'état de l'ESP32.
"""

import time

from fastapi import APIRouter
from app.config import settings, START_TIME
from app.models.system import SystemStatus
from app.services.device_monitor import esp32_monitor

router = APIRouter()


@router.get(
    "/status",
    response_model=SystemStatus,
    tags=["system"],
    summary="État du système",
    description="Retourne l'état global de l'API, y compris l'état de l'ESP32.",
)
async def system_status() -> SystemStatus:
    """Retourne l'état global de l'application.

    Inclut l'état de l'ESP32, la version de l'API, et l'état
    de la base de données.
    """
    uptime = time.monotonic() - START_TIME

    # Vérifier la base de données
    db_accessible = True
    try:
        from app.services.database import db
        conn = db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
    except Exception:
        db_accessible = False

    return SystemStatus(
        status="ok" if esp32_monitor.is_available else "degraded",
        uptime_seconds=uptime,
        version=settings.MILES_API_VERSION,
        esp32_online=esp32_monitor.is_available,
        esp32_error=esp32_monitor.last_error,
        ia_available=False,
        database_path=settings.MILES_DATABASE_PATH,
        database_accessible=db_accessible,
    )



