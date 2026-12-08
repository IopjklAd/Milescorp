"""Routes API pour l'intégration des capteurs MILES_API v0.2.0.

Fournit les endpoints suivants :
- Inventaire des capteurs (GET /api/v1/sensors)
- Consultation d'un capteur (GET /api/v1/sensors/{id})
- Dernière mesure (GET /api/v1/sensors/{id}/last)
- Historique des mesures (GET /api/v1/sensors/{id}/history)
- Disponibilité générale (GET /api/v1/sensors/availability)
- Télémétrie agrégée (GET /api/v1/sensors/telemetry)
"""

from fastapi import APIRouter, Query, Path, HTTPException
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
from app.services.sensor_service import SensorService
from app.services.database import Database
from app.providers.base import BaseProvider, SimulatedProvider

router = APIRouter(prefix="/api/v1/sensors", tags=["sensors"])


# Dependency injection helpers
def _get_service(
    provider: BaseProvider = ...,
    database: Database = ...,
) -> SensorService:
    """Récupère l'instance du service capteur."""
    from app.services.sensor_service import get_sensor_service
    return get_sensor_service(provider, database)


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
    db: Database = ...,
    provider: BaseProvider = ...,
) -> dict:
    """Liste tous les capteurs ou filtre par origine."""
    service = _get_service(provider, db)
    states = service.get_all_sensor_states()

    # Filtrer par origine si spécifié
    if origin is not None:
        states = {
            sid: s for sid, s in states.items() if s.data_origin == origin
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
                "unit": state.unit,
                "location": state.location,
                "total_measurements": len(service.get_measurements_history(sensor_id)),
                "online": state.online,
                "data_origin": state.data_origin.value,
                "consecutive_failures": state.consecutive_failures,
                "schema_version": state.schema_version,
            }
        )

    return {
        "sensors": sensors,
        "total": len(sensors),
        "data_origin": origin.value if origin else "mixed",
    }


@router.get(
    "/{sensor_id}",
    response_model=dict,
    summary="Détails d'un capteur",
    description="Retourne l'état détaillé d'un capteur identifié par son ID.",
)
async def get_sensor(
    sensor_id: str = Path(..., description="Identifiant unique du capteur"),
    db: Database = ...,
    provider: BaseProvider = ...,
) -> dict:
    """Retourne les détails d'un capteur spécifique."""
    service = _get_service(provider, db)
    state = service.get_sensor_state(sensor_id)

    if state is None:
        raise HTTPException(status_code=404, detail=f"Capteur {sensor_id} introuvable")

    last_measure = service.get_last_measurement(sensor_id)
    history = service.get_measurements_history(sensor_id, limit=10)

    # Récupérer la configuration
    config = (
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
            "unit": state.unit,
            "location": state.location,
            "online": state.online,
            "data_origin": state.data_origin.value,
            "consecutive_failures": state.consecutive_failures,
            "schema_version": state.schema_version,
            "last_seen": state.last_seen.isoformat() if state.last_seen else None,
        },
        "last_measurement": {
            "value": last_measure["value"] if last_measure else None,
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
    db: Database = ...,
) -> dict:
    """Retourne la dernière mesure d'un capteur."""
    service = _get_service(None, db)
    last = service.get_last_measurement(sensor_id)

    if last is None:
        raise HTTPException(
            status_code=404, detail=f"Aucune mesure disponible pour le capteur {sensor_id}"
        )

    return {
        "sensor_id": sensor_id,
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
    limit: int = Query(50, description="Nombre maximum de mesures"),
    offset: int = Query(0, description="Décalage pour pagination"),
    db: Database = ...,
) -> dict:
    """Retourne l'historique des mesures avec pagination."""
    service = _get_service(None, db)
    history = service.get_measurements_history(
        sensor_id=sensor_id,
        start_time=start,
        end_time=end,
        limit=limit,
        offset=offset,
    )

    count_service = _get_service(None, db)
    total = len(
        service.get_measurements_history(
            sensor_id=sensor_id,
            start_time=start,
            end_time=end,
            limit=100000,
            offset=0,
        )
    )

    return {
        "sensor_id": sensor_id,
        "measurements": history,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(history) < total,
    }


@router.get(
    "/availability",
    response_model=dict,
    summary="Disponibilité générale",
    description="Retourne le statut de disponibilité de tous les capteurs.",
)
async def get_availability(db: Database = ..., provider: BaseProvider = ...) -> dict:
    """Retourne la disponibilité générale de tous les capteurs."""
    service = _get_service(provider, db)
    states = service.get_all_sensor_states()

    online_count = sum(1 for s in states.values() if s.is_online())
    unavailable_count = sum(
        1 for s in states.values() if not s.is_online() and s.consecutive_failures > 0
    )
    stale_count = sum(1 for s in states.values() if service.is_stale_by_sensor(s))

    return {
        "total_sensors": len(states),
        "online_sensors": online_count,
        "unavailable_sensors": unavailable_count,
        "stale_sensors": stale_count,
        "detailed": {
            sid: {
                "online": s.is_online(),
                "last_seen": s.last_seen.isoformat() if s.last_seen else None,
                "consecutive_failures": s.consecutive_failures,
                "data_origin": s.data_origin.value,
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
async def get_telemetry(db: Database = ...) -> dict:
    """Retourne la télémétrie agrégée."""
    conn = db._get_connection()
    cursor = conn.cursor()

    # Compter le total des mesures
    cursor.execute("SELECT COUNT(*) FROM sensor_readings")
    total_measurements = cursor.fetchone()[0]

    # Moyille des valeurs (uniquement les mesures valides)
    cursor.execute(
        "SELECT AVG(value) FROM sensor_readings WHERE data_validity = 'valid'"
    )
    avg_value = cursor.fetchone()[0]

    # Mesures par unité
    cursor.execute(
        "SELECT unit, COUNT(*) FROM sensor_readings GROUP BY unit"
    )
    measurements_by_unit = {
        row[0]: row[1] for row in cursor.fetchall()
    }

    # Dernière mise à jour
    cursor.execute(
        "SELECT MAX(timestamp) FROM sensor_readings"
    )
    last_update = cursor.fetchone()[0]

    return {
        "total_measurements": total_measurements,
        "average_value": avg_value,
        "measurements_by_unit": measurements_by_unit,
        "last_update": last_update,
    }