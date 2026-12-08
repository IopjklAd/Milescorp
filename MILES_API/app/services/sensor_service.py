"""Service de traitement des mesures capteurs MILES_API v0.2.0.

Ce service fait le lien entre :
- Les providers (reel ou simule)
- Les models Pydantic (validation, normalisation)
- Le stockage SQLite (persistance, consultation)
- La detection de doublons et de donnees perimees
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from MILES_API.app.models.sensor import (
    Sensor,
    SensorRegistration,
    SensorResponse,
    SensorStatus,
    SensorHealth,
    DataOrigin,
    DataValidity,
    SensorType,
)
from MILES_API.app.providers.base import BaseProvider, SimulatedProvider
from MILES_API.app.services.database import Database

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

    def get_sensor_state(self, sensor_id: str) -> Optional[Sensor]:
        """Recupere l'etat actuel d'un capteur.

        Args:
            sensor_id: Identifiant unique du capteur.

        Returns:
            Etat du capteur ou None si inconnu.
        """
        sensor = self.provider.get_sensor(sensor_id)
        if sensor is None:
            return None
        return sensor

    def get_all_sensor_states(self) -> Dict[str, Sensor]:
        """Recupere l'etat de tous les capteurs connus.

        Returns:
            Dictionnaire des etats capteurs par ID.
        """
        return self.provider.get_all_sensors()

    # --- Enregistrement des mesures ---

    def record_measurement(
        self,
        sensor_id: str,
        reading: float,
        unit: str,
        location: Optional[str] = None,
        metadata: Optional[Dict] = None,
        data_origin: DataOrigin = DataOrigin.REAL,
    ) -> Optional[SensorRegistration]:
        """Enregistre une mesure de capteur apres validation.

        Cette methode :
        1. Valide les entrees via le modele SensorRegistration
        2. Determine la validite des donnees
        3. Crée un modèle SensorRegistration
        4. Enregistre en SQLite
        5. Met à jour l'état du capteur

        Args:
            sensor_id: Identifiant du capteur.
            reading: Valeur mesurée.
            unit: Unité de mesure.
            location: Emplacement optionnel.
            metadata: Métadonnées optionnelles.
            data_origin: Origine des données (real/simulated).

        Returns:
            SensorRegistration si succès, None en cas d'échec.
        """
        try:
            # 1. Création du modèle d'enregistrement
            reg = SensorRegistration(
                sensor_id=sensor_id,
                sensor_type=self._detect_sensor_type(unit),
                reading=reading,
                unit=unit,
                location=location,
                metadata=metadata or {},
                data_origin=data_origin,
            )

            # 2. Déterminer la validité
            validity = self._determine_validity(reg)

            # 3. Mettre à jour la validité dans l'enregistrement
            reg.data_validity = validity

            # 4. Enregistrer en SQLite
            self._store_measurement(reg)

            # 5. Mettre à jour l'état du capteur
            self._update_sensor_state(reg, validity)

            logger.info(
                "Mesure enregistrée: sensor_id=%s, value=%s %s, validity=%s",
                sensor_id,
                reading,
                unit,
                validity.value,
            )

            return reg

        except ValueError as e:
            logger.error("Erreur de validation lors de l'enregistrement: %s", e)
            return None
        except Exception as e:
            logger.error("Erreur inattendue lors de l'enregistrement: %s", e)
            return None

    # --- Consultation des données ---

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
               WHERE sensor_id = ? 
               ORDER BY timestamp DESC 
               LIMIT 1""",
            (sensor_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return {
            "sensor_id": row[1],
            "value": row[3],
            "unit": row[4],
            "timestamp_utc": row[1],
            "data_origin": row[6],
            "data_validity": row[7],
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

        # Construction de la requête avec filtres temporels
        query = """SELECT * FROM sensor_readings 
                   WHERE sensor_id = ? 
                   ORDER BY timestamp DESC"""

        params = [sensor_id]

        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time.isoformat())
        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time.isoformat())

        cursor.execute(query, params)
        rows = cursor.fetchall()

        # Appliquer le limite
        if limit:
            rows = rows[:limit]
        if offset:
            rows = rows[offset:]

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
                    "id": row[0],
                    "sensor_id": row[1],
                    "value": row[3],
                    "unit": row[4],
                    "timestamp_utc": row[1],
                    "data_origin": row[6],
                    "data_validity": row[7],
                    "metadata": row[5] if len(row) > 5 and row[5] else {},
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

    def is_duplicate(
        self, sensor_id: str, reading: float, unit: str, timestamp: datetime
    ) -> bool:
        """Détermine si une mesure est un doublon récent.

        Args:
            sensor_id: Identifiant du capteur.
            reading: Valeur à vérifier.
            unit: Unité de la valeur.
            timestamp: Horodatage de la mesure.

        Returns:
            True si la mesure est considérée comme un doublon.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()

        # Récupérer la mesure la plus récente du même capteur avec la même unité
        cursor.execute(
            """SELECT value, timestamp FROM sensor_readings 
               WHERE sensor_id = ? 
               AND unit = ? 
               AND timestamp > ? 
               ORDER BY timestamp DESC 
               LIMIT 1""",
            (sensor_id, unit, timestamp.isoformat()),
        )

        row = cursor.fetchone()
        if row is None:
            return False

        last_value = row[0]
        last_timestamp = row[1]

        # Un doublon si la même valeur dans les 5 minutes précédentes
        from datetime import datetime as _dt

        if isinstance(last_timestamp, str):
            last_ts = _dt.fromisoformat(last_timestamp)
        else:
            last_ts = last_timestamp

        time_diff = (timestamp - last_ts).total_seconds()
        if time_diff < 300:  # 5 minutes
            # Valeur très proche (dans 0.01 unité)
            if abs(reading - last_value) <= self._duplicate_threshold:
                return True

        return False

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
               WHERE sensor_id = ? 
               ORDER BY timestamp DESC 
               LIMIT 1""",
            (sensor_id,),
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

        age = (datetime.now(timezone.utc) - last_ts).total_seconds()
        return age > max_age_seconds

    def is_stale_by_sensor(self, sensor_id: str) -> bool:
        """Vérifie si un capteur spécifique a des données périmées.

        Args:
            sensor_id: Identifiant du capteur.

        Returns:
            True si les données sont périmées.
        """
        return self.is_stale(sensor_id)

    # --- Gestion de l'état du capteur ---

    def _determine_validity(self, reg: SensorRegistration) -> DataValidity:
        """Détermine l'état de validité d'un enregistrement.

        Règles :
        - Si l'unité n'est pas reconnue -> INVALID
        - Si la valeur hors bornes -> INVALID
        - Par défaut -> VALID

        Args:
            reg: Enregistrement de mesure à valider.

        Returns:
            État de validité.
        """
        # Vérifier l'unité reconnue
        recognized_units: set[str] = {"°C", "hPa", "m", "%", "kg", "Pa"}
        if reg.unit not in recognized_units:
            return DataValidity.INVALID

        # Vérifier les bornes selon le type
        if reg.unit == "°C" and (reg.reading < -50 or reg.reading > 100):
            return DataValidity.INVALID
        if reg.unit == "%" and (reg.reading < 0 or reg.reading > 100):
            return DataValidity.INVALID
        if reg.unit == "m" and reg.reading < 0:
            return DataValidity.INVALID

        return DataValidity.VALID

    def _store_measurement(self, reg: SensorRegistration) -> None:
        """Stocke une mesure en base de données SQLite.

        Args:
            reg: Enregistrement de mesure à stocker.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()

        # Vérifier si c'est un doublon avant d'insérer
        if self.is_duplicate(
            reg.sensor_id,
            reg.reading,
            reg.unit,
            datetime.now(timezone.utc),
        ):
            logger.debug(
                "Mesure détectée comme doublon, ignorée: sensor_id=%s", reg.sensor_id
            )
            return

        # Insérer la mesure
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute(
            """INSERT INTO sensor_readings 
               (timestamp, sensor_id, value, unit, metadata_json, data_origin, data_validity) 
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                now,
                reg.sensor_id,
                reg.reading,
                reg.unit,
                str(reg.metadata or {}),
                reg.data_origin.value,
                reg.data_validity.value,
            ),
        )

        # Mettre à jour sensor_config si nouveau capteur
        cursor.execute(
            "SELECT sensor_id FROM sensor_config WHERE sensor_id = ?",
            (reg.sensor_id,),
        )
        if cursor.fetchone() is None:
            cursor.execute(
                """INSERT INTO sensor_config (sensor_id, location, unit, is_active, schema_version)
                   VALUES (?, ?, ?, 1, ?)""",
                (
                    reg.sensor_id,
                    reg.location,
                    reg.unit,
                    "v1.1",
                ),
            )

        # Mettre à jour sensor_health
        cursor.execute(
            "SELECT sensor_id FROM sensor_health WHERE sensor_id = ?",
            (reg.sensor_id,),
        )
        if cursor.fetchone() is None:
            cursor.execute(
                """INSERT INTO sensor_health 
                   (sensor_id, online, last_seen, data_origin, data_validity) 
                   VALUES (?, 1, ?, ?, ?)""",
                (
                    reg.sensor_id,
                    now,
                    reg.data_origin.value,
                    reg.data_validity.value,
                ),
            )
        else:
            # Mise à jour
            now_str = datetime.now(timezone.utc).isoformat()
            validity = self._determine_validity(reg)
            if validity == DataValidity.VALID:
                new_failures = 0
            else:
                cursor.execute(
                    "SELECT consecutive_failures FROM sensor_health WHERE sensor_id = ?",
                    (reg.sensor_id,),
                )
                row = cursor.fetchone()
                new_failures = (row[0] + 1) if row and row[0] is not None else 1

            cursor.execute(
                """UPDATE sensor_health 
                   SET online = ?, last_seen = ?, consecutive_failures = ?, data_validity = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE sensor_id = ?""",
                (
                    validity == DataValidity.VALID,
                    now_str,
                    new_failures,
                    validity.value,
                    reg.sensor_id,
                ),
            )

        conn.commit()

    def _update_sensor_state(
        self, reg: SensorRegistration, validity: DataValidity
    ) -> None:
        """Met à jour l'état du capteur après enregistrement.

        Args:
            reg: Enregistrement de mesure.
            validity: Validité déterminée.
        """
        conn = self.database._get_connection()
        cursor = conn.cursor()

        now = datetime.now(timezone.utc).isoformat()

        # Vérifier si le capteur existe déjà en santé
        cursor.execute(
            "SELECT online, consecutive_failures, data_validity FROM sensor_health WHERE sensor_id = ?",
            (reg.sensor_id,),
        )
        row = cursor.fetchone()

        if row is None:
            # Nouveau capteur - insérer
            cursor.execute(
                """INSERT INTO sensor_health 
                   (sensor_id, online, last_seen, consecutive_failures, data_origin, data_validity) 
                   VALUES (?, 1, ?, 0, ?, ?)""",
                (reg.sensor_id, now, reg.data_origin.value, validity.value),
            )
        else:
            # Mise à jour
            if validity == DataValidity.VALID:
                new_failures = 0
            else:
                new_failures = (row[1] + 1) if row and row[1] is not None else 1

            cursor.execute(
                """UPDATE sensor_health 
                   SET online = ?, last_seen = ?, consecutive_failures = ?, data_validity = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE sensor_id = ?""",
                (validity == DataValidity.VALID, now, new_failures, validity.value, reg.sensor_id),
            )

        conn.commit()

    # --- Fabrication de type de capteur ---

    def _detect_sensor_type(self, unit: str) -> SensorType:
        """Détermine le type de capteur à partir de l'unité.

        Args:
            unit: Unité de mesure.

        Returns:
            Type de capteur SensorType.
        """
        unit_to_type: dict[str, SensorType] = {
            "°C": SensorType.TEMPERATURE,
            "hPa": SensorType.PRESSURE,
            "%": SensorType.HUMIDITY,
            "m": SensorType.GENERIC,
            "kg": SensorType.GENERIC,
            "Pa": SensorType.PRESSURE,
        }
        return unit_to_type.get(unit, SensorType.GENERIC)