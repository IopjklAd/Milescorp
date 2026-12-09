"""Service de traitement des mesures capteurs MILES_API v0.2.0.

Ce service fait le lien entre :
- Les providers (reel ou simule)
- Les models Pydantic (validation, normalisation)
- Le stockage SQLite (persistance, consultation)
- La detection de doublons et de donnees perimees
"""

from __future__ import annotations

import logging
import json
import math
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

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
from app.providers.base import BaseProvider, SimulatedProvider
from app.services.database import Database

logger = logging.getLogger("miles.services.sensor")


class SensorService:
    """Service de traitement des mesures capteurs.

    Responsabilites :
    - Recuperation des donnees depuis les providers
    - Validation Pydantic des entrees
    - Normalisation des donnees
    - Detection des doublons
    - Gestion des erreurs
    - Detection des donnees perimees
    - Enregistrement SQLite
    - Consultation des donnees
    - Gestion des sources indisponibles
    """

    def __init__(self, provider: BaseProvider, database: Database) -> None:
        """Initialise le service capteur.

        Args:
            provider: Provider de donnees capteurs (reel ou simule).
            database: Gestionnaire de base de donnees SQLite.
        """
        self.provider = provider
        self.database = database
        self._duplicate_threshold: float = 0.01  # Seuil de duplicat en units

    # --- Recuperation des donnees ---


    def get_sensor_state(
        self, sensor_id: str
    ) -> Optional[Sensor]:

        return self.get_all_sensor_states().get(sensor_id)



    def get_all_sensor_states(self) -> Dict[str, Sensor]:

        states = self.provider.get_all_sensors()

        if not self.provider.is_simulated:
            return states

        conn = self.database._get_connection()

        rows = conn.execute(
            """SELECT c.sensor_id, c.location, c.unit,
                      h.online, h.last_seen,
                      h.consecutive_failures
               FROM sensor_config c
               JOIN sensor_health h
                 ON h.sensor_id = c.sensor_id
               WHERE h.data_origin = 'simulated'
                 AND c.is_active = 1"""
        ).fetchall()

        for row in rows:
            sid = row["sensor_id"]
            latest = self.get_last_measurement(sid)

            if latest is None:
                continue

            if latest["data_origin"] != "simulated":
                continue

            current = states.get(sid)

            values = (
                current.model_dump()
                if current is not None else {
                    "id": sid,
                    "type": self._detect_sensor_type(row["unit"])
                }
            )

            values.update({
                "location": row["location"],
                "online": bool(row["online"]),
                "last_seen": datetime.fromisoformat(
                    row["last_seen"]
                ),
                "consecutive_failures": row["consecutive_failures"],
                "last_reading": latest["value"],
                "last_reading_at": datetime.fromisoformat(
                    latest["timestamp_utc"]
                ),
                "last_reading_origin": DataOrigin.SIMULATED,
                "last_reading_validity": DataValidity(
                    latest["data_validity"]
                )
            })

            states[sid] = Sensor.model_validate(values)

        return states


    def record_measurement(
        self,
        sensor_id: str,
        reading: float,
        unit: str,
        location: Optional[str] = None,
        metadata: Optional[Dict] = None,
        data_origin: DataOrigin = DataOrigin.UNKNOWN,
    ) -> Optional[SensorRegistration]:

        try:
            if not isinstance(sensor_id, str) or not sensor_id.strip():
                raise ValueError("Invalid sensor ID")

            if isinstance(reading, bool):
                raise ValueError("Boolean reading rejected")

            if not isinstance(reading, (int, float)):
                raise ValueError("Invalid numeric reading")

            if not math.isfinite(reading):
                raise ValueError("Non-finite reading")

            state = self.provider.get_sensor(sensor_id)

            if state is None and isinstance(
                self.provider, SimulatedProvider
            ):
                restored = self.get_sensor_state(sensor_id)

                if restored is not None:
                    self.provider.set_sensor_config(
                        sensor_id,
                        type=restored.type,
                        location=restored.location,
                        metadata=restored.metadata
                    )

                    state = self.provider.get_sensor(sensor_id)

            if state is None:
                raise ValueError("Unknown sensor")

            allowed_units = {
                SensorType.TEMPERATURE: {
                    "\u00b0C", "\u00b0F", "K"
                },
                SensorType.HUMIDITY: {"%", "%RH"},
                SensorType.PRESSURE: {"Pa", "hPa", "kPa"}
            }

            supported_units = {
                "\u00b0C", "\u00b0F", "K",
                "%", "%RH", "Pa", "hPa", "kPa",
                "dBm", "dB", "ms", "s", "V", "mV",
                "A", "mA", "W", "mW", "m", "cm",
                "mm", "lux", "ppm", "Hz", "B",
                "count", "1"
            }

            if not isinstance(unit, str) or unit not in supported_units:
                raise ValueError("Unsupported unit")

            allowed = allowed_units.get(state.type)

            if allowed is not None and unit not in allowed:
                raise ValueError("Incompatible sensor unit")

            if self.provider.is_simulated:
                origin = DataOrigin.SIMULATED
            else:
                origin = DataOrigin.UNKNOWN

            if metadata is not None and not isinstance(metadata, dict):
                raise ValueError("Metadata must be a dictionary")

            json.dumps(metadata or {}, allow_nan=False)

            reg = SensorRegistration(
                sensor_id=sensor_id,
                sensor_type=state.type,
                reading=reading,
                unit=unit,
                location=location,
                metadata=metadata or {},
                data_origin=origin
            )

            validity = self._determine_validity(reg)
            reg.data_validity = validity

            timestamp = datetime.now(timezone.utc)

            stored = self._store_measurement(reg, timestamp)

            if not stored:
                return None

            try:
                if isinstance(self.provider, SimulatedProvider):
                    self.provider.add_measurement(sensor_id, {
                        "timestamp_utc": timestamp.isoformat(),
                        "reading": reg.reading,
                        "unit": reg.unit,
                        "data_origin": origin.value,
                        "data_validity": validity.value
                    })

                    self.provider.update_sensor_state(
                        sensor_id,
                        validity == DataValidity.VALID,
                        None if validity == DataValidity.VALID
                        else "Invalid measurement"
                    )
            except Exception:
                logger.exception(
                    "Measurement committed but provider "
                    "synchronization failed: %s",
                    sensor_id
                )

            return reg

        except Exception as exc:
            logger.error("Measurement rejected or failed: %s", exc)
            return None


    def _visible_origin(self):
        return (
            DataOrigin.SIMULATED.value
            if self.provider.is_simulated
            else DataOrigin.REAL.value
        )

    def get_last_measurement(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        """Recupère la dernière mesure d'un capteur.

        Args:
            sensor_id: Identifiant du capteur.

        Returns:
            Dictionnaire avec la dernière mesure ou None.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM sensor_readings 
               WHERE sensor_id = ? AND data_origin = ?
               ORDER BY timestamp DESC, id DESC
               LIMIT 1""",
            (sensor_id, self._visible_origin()),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return {
            "sensor_id": row["sensor_id"],
            "value": row["value"],
            "unit": row["unit"],
            "timestamp_utc": row["timestamp"],
            "data_origin": row["data_origin"],
            "data_validity": row["data_validity"],
        }

    def get_measurements_history(
        self,
        sensor_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Recupère l'historique des mesures d'un capteur.

        Args:
            sensor_id: Identifiant du capteur.
            start_time: Temps de début (optionnel, filtre temporel).
            end_time: Temps de fin (optionnel, filtre temporel).
            limit: Nombre maximum de résultats (optionnel).
            offset: Décalage pour pagination (optionnel).

        Returns:
            Liste de dictionnaires de mesures.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()

        where, params = self._history_filters(
            sensor_id, start_time, end_time
        )

        query = (
            "SELECT * FROM sensor_readings WHERE "
            + where
            + " ORDER BY timestamp DESC, id DESC"
        )

        if offset < 0:
            raise ValueError("Invalid offset")

        if limit is not None:
            if limit < 1:
                raise ValueError("Invalid limit")
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])
        elif offset:
            query += " LIMIT -1 OFFSET ?"
            params.append(offset)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        results = []
        for row in rows:
            # Récupérer la configuration du capteur
            cursor.execute(
                "SELECT location, unit, schema_version FROM sensor_config WHERE sensor_id = ?",
                (sensor_id,),
            )
            config_row = cursor.fetchone()

            results.append(
                {
                    "id": row["id"],
                    "sensor_id": row["sensor_id"],
                    "value": row["value"],
                    "unit": row["unit"],
                    "timestamp_utc": row["timestamp"],
                    "data_origin": row["data_origin"],
                    "data_validity": row["data_validity"],
                    "metadata": self._decode_metadata(row["metadata_json"]),
                    "config": {
                        "location": config_row[0] if config_row else None,
                        "unit": config_row[1] if config_row else None,
                        "schema_version": config_row[2] if config_row else "v1.1",
                    }
                    if config_row
                    else None,
                }
            )

        return results

    # --- Détection de doublons et données périmées ---

    def _history_filters(
        self, sensor_id, start_time=None, end_time=None
    ):
        clauses = ["sensor_id = ?", "data_origin = ?"]
        params = [sensor_id, self._visible_origin()]

        for value in (start_time, end_time):
            if value is not None and value.utcoffset() is None:
                raise ValueError("Timezone required")

        if start_time and end_time and start_time > end_time:
            raise ValueError("Invalid date range")

        if start_time:
            clauses.append("timestamp >= ?")
            params.append(
                start_time.astimezone(timezone.utc).isoformat()
            )

        if end_time:
            clauses.append("timestamp <= ?")
            params.append(
                end_time.astimezone(timezone.utc).isoformat()
            )

        return " AND ".join(clauses), params

    def count_measurements(
        self, sensor_id, start_time=None, end_time=None
    ):
        where, params = self._history_filters(
            sensor_id, start_time, end_time
        )

        conn = self.database._get_connection()

        row = conn.execute(
            "SELECT COUNT(*) FROM sensor_readings WHERE " + where,
            params
        ).fetchone()

        return row[0]


    def is_duplicate(
        self, sensor_id: str, reading: float,
        unit: str, timestamp: datetime
    ) -> bool:

        if timestamp.utcoffset() is None:
            raise ValueError("Timezone required")

        stamp = timestamp.astimezone(
            timezone.utc
        ).isoformat()

        conn = self.database._get_connection()

        row = conn.execute(
            """SELECT 1 FROM sensor_readings
               WHERE sensor_id = ?
               AND timestamp = ?
               AND unit = ?
               AND value = ?
               LIMIT 1""",
            (sensor_id, stamp, unit, reading)
        ).fetchone()

        return row is not None


    def is_stale(self, sensor_id: str, max_age_seconds: int = 300) -> bool:
        """Vérifie si la dernière mesure d'un capteur est périmée.

        Args:
            sensor_id: Identifiant du capteur.
            max_age_seconds: Âge maximum en secondes (défaut: 300 = 5 min).

        Returns:
            True si la dernière mesure est périmée.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """SELECT timestamp FROM sensor_readings 
               WHERE sensor_id = ? AND data_origin = ?
               ORDER BY timestamp DESC, id DESC
               LIMIT 1""",
            (sensor_id, self._visible_origin()),
        )

        row = cursor.fetchone()
        if row is None:
            # Aucune mesure, considérer comme indisponible
            return True

        last_timestamp = row[0]
        if isinstance(last_timestamp, str):
            from datetime import datetime as _dt2

            last_ts = _dt2.fromisoformat(last_timestamp)
        else:
            last_ts = last_timestamp

        if last_ts.utcoffset() is None:
            return True

        age = (
            datetime.now(timezone.utc) - last_ts
        ).total_seconds()

        return age < 0 or age >= max_age_seconds

    def is_stale_by_sensor(self, sensor_id: str) -> bool:
        """Vérifie si un capteur spécifique a des données périmées.

        Args:
            sensor_id: Identifiant du capteur.

        Returns:
            True si les données sont périmées.
        """
        return self.is_stale(sensor_id)

    # --- Gestion de l'état du capteur ---


    def _determine_validity(
        self, reg: SensorRegistration
    ) -> DataValidity:

        if not math.isfinite(reg.reading):
            return DataValidity.INVALID

        if reg.sensor_type == SensorType.HUMIDITY:
            if reg.unit in {"%", "%RH"}:
                if not 0 <= reg.reading <= 100:
                    return DataValidity.INVALID

        if reg.unit == "K" and reg.reading < 0:
            return DataValidity.INVALID

        if reg.unit == "\u00b0C" and reg.reading < -273.15:
            return DataValidity.INVALID

        if reg.unit == "\u00b0F" and reg.reading < -459.67:
            return DataValidity.INVALID

        return DataValidity.VALID



    def _store_measurement(
        self, reg: SensorRegistration,
        timestamp: datetime
    ) -> bool:

        conn = self.database._get_connection()
        stamp = timestamp.isoformat()

        valid = reg.data_validity == DataValidity.VALID

        if conn.in_transaction:
            raise RuntimeError("Unexpected active transaction")

        with conn:
            conn.execute("BEGIN IMMEDIATE")

            if self.is_duplicate(
                reg.sensor_id, reg.reading,
                reg.unit, timestamp
            ):
                return False

            existing = conn.execute(
                """SELECT unit FROM sensor_config
                   WHERE sensor_id = ?""",
                (reg.sensor_id,)
            ).fetchone()

            if existing is not None and existing[0] != reg.unit:
                raise ValueError("Sensor unit changed")

            conn.execute(
                """INSERT INTO sensor_config
                   (sensor_id, location, unit,
                    is_active, schema_version)
                   VALUES (?, ?, ?, 1, 'v1.1')
                   ON CONFLICT(sensor_id) DO NOTHING""",
                (reg.sensor_id, reg.location, reg.unit)
            )

            conn.execute(
                """INSERT INTO sensor_readings
                   (timestamp, sensor_id, value, unit,
                    metadata_json, data_origin, data_validity)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    stamp,
                    reg.sensor_id,
                    reg.reading,
                    reg.unit,
                    json.dumps(
                        reg.metadata or {},
                        ensure_ascii=False,
                        allow_nan=False
                    ),
                    reg.data_origin.value,
                    reg.data_validity.value
                )
            )

            conn.execute(
                """INSERT INTO sensor_health
                   (sensor_id, online, last_seen,
                    consecutive_failures,
                    data_origin, data_validity, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(sensor_id) DO UPDATE SET
                    online = excluded.online,
                    last_seen = excluded.last_seen,
                    consecutive_failures =
                        CASE WHEN excluded.online = 1 THEN 0
                        ELSE sensor_health.consecutive_failures + 1
                        END,
                    data_origin = excluded.data_origin,
                    data_validity = excluded.data_validity,
                    updated_at = excluded.updated_at""",
                (
                    reg.sensor_id,
                    int(valid),
                    stamp,
                    0 if valid else 1,
                    reg.data_origin.value,
                    reg.data_validity.value,
                    stamp
                )
            )

        return True



    def _detect_sensor_type(self, unit: str) -> SensorType:

        if unit in {"\u00b0C", "\u00b0F", "K"}:
            return SensorType.TEMPERATURE

        if unit in {"%", "%RH"}:
            return SensorType.HUMIDITY

        if unit in {"Pa", "hPa", "kPa"}:
            return SensorType.PRESSURE

        return SensorType.GENERIC


    @staticmethod
    def _decode_metadata(raw):
        if not raw:
            return {}

        try:
            value = json.loads(raw)
        except (ValueError, TypeError):
            return {"legacy_raw": raw}

        if isinstance(value, dict):
            return value

        return {"legacy_value": value}
