"""Routes API pour l'intégration des capteurs MILES_API v0.2.0.

Fournit les endpoints suivants :
- Inventaire des capteurs (GET /api/v1/sensors)
- Consultation d'un capteur (GET /api/v1/sensors/{id})
- Dernière mesure (GET /api/v1/sensors/{id}/last)
- Historique des mesures (GET /api/v1/sensors/{id}/history)
- Disponibilité générale (GET /api/v1/sensors/availability)
- Télémétrie agrégée (GET /api/v1/sensors/telemetry)
"""

import asyncio

from fastapi import Request, APIRouter, Query, Path, HTTPException, Depends
from typing import Optional, List
from datetime import datetime

from app.models.sensor import (
    Sensor,
    SensorRegistration,
    SensorResponse,
    SensorStatus,
    SensorHealth,
    DataOrigin,
    DataValidity,
    SensorType,
)
from app.providers.esp32 import ESP32Provider
from app.services.esp_service import ESP32Service
from app.services.sensor_service import SensorService
from app.services.database import Database, db as global_db
from app.providers.base import BaseProvider, SimulatedProvider

router = APIRouter(prefix="/api/v1/sensors", tags=["sensors"])


class UnavailableProvider(BaseProvider):
    @property
    def supported_sensor_types(self) -> tuple:
        return ()

    def get_sensor(self, sensor_id):
        return None

    def get_measurement(self, sensor_id):
        return None

    def get_all_sensors(self):
        return {}

    def update_sensor_state(self, sensor_id, online, error=None):
        raise RuntimeError("Physical provider unavailable")


_default_provider = UnavailableProvider()


async def get_database() -> Database:
    return global_db


async def get_provider(request: Request) -> BaseProvider:
    return getattr(request.app.state, "sensor_provider", None) or _default_provider


def _online(sensor, provider):
    # A host clock correction must not override embedded availability.
    return sensor.online if isinstance(provider, ESP32Provider) else sensor.is_online()


def _get_service(
    provider: Optional[BaseProvider],
    database: Database
) -> SensorService:
    if isinstance(provider, ESP32Provider):
        return ESP32Service(provider, database)
    return SensorService(
        provider if provider is not None else _default_provider,
        database
    )


@router.get(
    "",
    response_model=dict,
    summary="Lister les capteurs",
    description="Retourne la liste de tous les capteurs enregistrés avec leur état.",
)
async def list_sensors(
    origin: Optional[DataOrigin] = Query(
        None,
        description="Filtrer par origine des données (real/simulated/unknown)",
    ),
    db: Database = Depends(get_database),
    provider: BaseProvider = Depends(get_provider),
) -> dict:
    """Liste tous les capteurs ou filtre par origine."""
    service = _get_service(provider, db)
    states = service.get_all_sensor_states()

    # Filtrer par origine si spécifié
    if origin is not None:
        states = {
            sid: s for sid, s in states.items() if s.last_reading_origin == origin
        }

    sensors = []
    for sensor_id, state in states.items():
        last_measure = service.get_last_measurement(sensor_id)
        sensors.append(
            {
                "id": sensor_id,
                "type": state.type,
                "last_reading": state.last_reading,
                "last_reading_at": state.last_reading_at.isoformat()
                if state.last_reading_at
                else None,
                "unit": last_measure["unit"] if last_measure else None,
                "location": state.location,
                "total_measurements": service.count_measurements(sensor_id),
                "online": _online(state, provider),
                "data_origin": (state.last_reading_origin or DataOrigin.UNKNOWN).value,
                "consecutive_failures": state.consecutive_failures,
                "schema_version": state.schema_version,
                **({"changed_at_ms": state.metadata.get("changed_at_ms")}
                   if isinstance(provider, ESP32Provider) and sensor_id == "motion_01" else {}),
                "data_validity": state.last_reading_validity.value,
                "error": state.last_error,
            }
        )

    return {
        "sensors": sensors,
        "total": len(sensors),
        "data_origin": origin.value if origin else "mixed",
    }


@router.get(
    "/availability",
    response_model=dict,
    summary="Disponibilité générale",
    description="Retourne le statut de disponibilité de tous les capteurs.",
)
async def get_availability(db: Database = Depends(get_database), provider: BaseProvider = Depends(get_provider)) -> dict:
    """Retourne la disponibilité générale de tous les capteurs."""
    service = _get_service(provider, db)
    states = service.get_all_sensor_states()

    online_count = sum(1 for s in states.values() if _online(s, provider))
    unavailable_count = sum(
        1 for s in states.values() if not _online(s, provider)
    )
    stale_count = sum(1 for s in states.values() if service.is_stale_by_sensor(s.id))

    return {
        "total_sensors": len(states),
        "online_sensors": online_count,
        "unavailable_sensors": unavailable_count,
        "stale_sensors": stale_count,
        "detailed": {
            sid: {
                "online": _online(s, provider),
                "last_seen": s.last_seen.isoformat() if s.last_seen else None,
                "consecutive_failures": s.consecutive_failures,
                "data_origin": (s.last_reading_origin or DataOrigin.UNKNOWN).value,
            }
            for sid, s in states.items()
        },
    }


@router.get(
    "/telemetry",
    response_model=dict,
    summary="Télémétrie agrégée",
    description="Retourne des statistiques agrégées sur toutes les mesures.",
)
async def get_telemetry(
    db: Database = Depends(get_database),
    provider: BaseProvider = Depends(get_provider)
) -> dict:
    """Retourne la télémétrie agrégée."""
    if isinstance(provider, ESP32Provider):
        return await asyncio.to_thread(ESP32Service(provider, db).telemetry)
    conn = db._get_connection()
    cursor = conn.cursor()
    origin = (
        "simulated" if provider.is_simulated else "real"
    )

    # Compter le total des mesures
    cursor.execute(
        "SELECT COUNT(*) FROM sensor_readings "
        "WHERE data_origin = ?", (origin,)
    )
    total_measurements = cursor.fetchone()[0]

    cursor.execute(
        """SELECT sensor_id, unit, data_origin,
                  COUNT(*), MIN(value), MAX(value), AVG(value)
           FROM sensor_readings
           WHERE data_validity = 'valid' AND data_origin = ?
           GROUP BY sensor_id, unit, data_origin
           ORDER BY sensor_id, unit, data_origin""",
        (origin,)
    )

    statistics = [
        {
            "sensor_id": row[0],
            "unit": row[1],
            "data_origin": row[2],
            "count": row[3],
            "minimum": row[4],
            "maximum": row[5],
            "average": row[6]
        }
        for row in cursor.fetchall()
    ]

    # Mesures par unité
    cursor.execute(
        "SELECT unit, COUNT(*) FROM sensor_readings "
        "WHERE data_origin = ? GROUP BY unit",
        (origin,)
    )
    measurements_by_unit = {
        row[0]: row[1] for row in cursor.fetchall()
    }

    # Dernière mise à jour
    cursor.execute(
        "SELECT MAX(timestamp) FROM sensor_readings "
        "WHERE data_origin = ?", (origin,)
    )
    last_update = cursor.fetchone()[0]

    return {
        "total_measurements": total_measurements,
        "average_value": None,
        "statistics": statistics,
        "measurements_by_unit": measurements_by_unit,
        "last_update": last_update,
    }


@router.get("/connector/actuators")
async def connector_actuators(provider: BaseProvider = Depends(get_provider)):
    """Dernier diagnostic des sorties, sans commande ni confirmation de réception."""
    if isinstance(provider, ESP32Provider):
        return provider.actuator_status()
    return dict(available=False, error="disabled", received_utc=None, led=None, ir=None)


@router.get("/connector/status")
async def connector_status(provider: BaseProvider = Depends(get_provider)):
    if isinstance(provider, ESP32Provider):
        return provider.health_check()
    return {"enabled": False}


@router.get(
    "/{sensor_id}",
    response_model=dict,
    summary="Détails d'un capteur",
    description="Retourne l'état détaillé d'un capteur identifié par son ID.",
)
async def get_sensor(
    sensor_id: str = Path(..., description="Identifiant unique du capteur"),
    db: Database = Depends(get_database),
    provider: BaseProvider = Depends(get_provider),
) -> dict:
    """Retourne les détails d'un capteur spécifique."""
    service = _get_service(provider, db)
    state = service.get_sensor_state(sensor_id)

    if state is None:
        raise HTTPException(status_code=404, detail=f"Capteur {sensor_id} introuvable")

    last_measure = service.get_last_measurement(sensor_id)
    history = service.get_measurements_history(sensor_id, limit=10)

    # Récupérer la configuration
    config = None if isinstance(provider, ESP32Provider) else (
        db._get_connection()
        .cursor()
        .execute("SELECT location, unit, schema_version FROM sensor_config WHERE sensor_id = ?", (sensor_id,))
    ).fetchone()

    return {
        "sensor": {
            "id": state.id,
            "type": state.type.value,
            "last_reading": state.last_reading,
            "last_reading_at": (
                state.last_reading_at.isoformat() if state.last_reading_at else None
            ),
            "unit": last_measure["unit"] if last_measure else None,
            "location": state.location,
            "online": _online(state, provider),
            "data_origin": (state.last_reading_origin or DataOrigin.UNKNOWN).value,
            "consecutive_failures": state.consecutive_failures,
            "schema_version": state.schema_version,
            "data_validity": state.last_reading_validity.value,
            "error": state.last_error,
            "last_seen": state.last_seen.isoformat() if state.last_seen else None,
        },
        "last_measurement": {
            "value": last_measure["value"] if last_measure else None,
            **({"metadata": last_measure["metadata"]}
               if isinstance(provider, ESP32Provider) and sensor_id == "motion_01" else {}),
            "unit": last_measure["unit"] if last_measure else None,
            "timestamp_utc": last_measure["timestamp_utc"] if last_measure else None,
            "data_origin": last_measure["data_origin"] if last_measure else None,
            "data_validity": last_measure["data_validity"] if last_measure else None,
        }
        if last_measure
        else None,
        "measurement_history": history,
        "sensor_config": {
            "location": config[0] if config else None,
            "unit": config[1] if config else None,
            "schema_version": config[2] if config else "v1.1",
        }
        if config
        else None,
        "is_stale": service.is_stale(sensor_id),
    }


@router.get(
    "/{sensor_id}/last",
    response_model=dict,
    summary="Dernière mesure",
    description="Retourne la dernière mesure disponible pour un capteur.",
)
async def get_last_measurement(
    sensor_id: str = Path(..., description="Identifiant unique du capteur"),
    db: Database = Depends(get_database),
    provider: BaseProvider = Depends(get_provider),
) -> dict:
    """Retourne la dernière mesure d'un capteur."""
    service = _get_service(provider, db)
    last = service.get_last_measurement(sensor_id)

    if last is None:
        raise HTTPException(
            status_code=404, detail=f"Aucune mesure disponible pour le capteur {sensor_id}"
        )

    return {
        "sensor_id": sensor_id,
        **({"metadata": last["metadata"], "error": last["error"]}
           if isinstance(provider, ESP32Provider) else {}),
        "value": last["value"],
        "unit": last["unit"],
        "timestamp_utc": last["timestamp_utc"],
        "data_origin": last["data_origin"],
        "data_validity": last["data_validity"],
    }


@router.get(
    "/{sensor_id}/history",
    response_model=dict,
    summary="Historique des mesures",
    description="Retourne l'historique des mesures avec pagination et filtres.",
)
async def get_measurement_history(
    sensor_id: str = Path(..., description="Identifiant unique du capteur"),
    start: Optional[datetime] = Query(
        None, description="Date de début (format ISO 8601)"
    ),
    end: Optional[datetime] = Query(
        None, description="Date de fin (format ISO 8601)"
    ),
    limit: int = Query(50, ge=1, le=1000, description="Nombre maximum de mesures"),
    offset: int = Query(0, ge=0, description="Décalage pour pagination"),
    db: Database = Depends(get_database),
    provider: BaseProvider = Depends(get_provider),
) -> dict:
    """Retourne l'historique des mesures avec pagination."""
    service = _get_service(provider, db)
    try:
        history = service.get_measurements_history(
            sensor_id=sensor_id,
            start_time=start,
            end_time=end,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail=str(exc)
        ) from exc

    total = service.count_measurements(
        sensor_id=sensor_id,
        start_time=start,
        end_time=end
    )

    return {
        "sensor_id": sensor_id,
        "measurements": history,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(history) < total,
    }
