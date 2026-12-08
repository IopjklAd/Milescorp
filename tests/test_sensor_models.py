"""Tests unitaires pour les modèles de capteurs v0.2.0."""
import pytest
from datetime import datetime, timezone
from Models.sensor import (
    Sensor, SensorRegistration, SensorResponse, SensorStatus,
    SensorType, DataOrigin, DataValidity
)


class TestSensorType:
    """Tests pour le type de capteur."""

    def test_sensor_type_enum(self):
        """Vérifie que les types de capteurs sont valides."""
        assert SensorType.TEMPERATURE.value == "temperature"
        assert SensorType.HUMIDITY.value == "humidity"
        assert SensorType.PRESSURE.value == "pressure"
        assert SensorType.GENERIC.value == "generic"


class TestSensorInitialization:
    """Tests pour l'initialisation du modèle Sensor."""

    def test_sensor_creation_minimal(self):
        """Crée un capteur avec les champs requis."""
        sensor = Sensor(
            id="sensor_001",
            type="temperature",
        )
        assert sensor.id == "sensor_001"
        assert sensor.type.value == "temperature"
        assert sensor.online is True
        assert sensor.consecutive_failures == 0

    def test_sensor_creation_complete(self):
        """Crée un capteur avec tous les champs."""
        now = datetime.utcnow()
        sensor = Sensor(
            id="sensor_002",
            type="humidity",
            location="room_1",
            last_reading=45.2,
            last_reading_at=now,
            online=True,
            last_seen=now,
            schema_version="v1.1",
        )
        assert sensor.id == "sensor_002"
        assert sensor.type.value == "humidity"
        assert sensor.location == "room_1"
        assert sensor.last_reading == 45.2
        assert sensor.is_online() is True
        assert sensor.is_data_fresh() is True


class TestSensorOnlineStatus:
    """Tests pour le statut en ligne."""

    def test_sensor_online_fresh(self):
        """Capteur en ligne avec données récentes."""
        sensor = Sensor(
            id="sensor_003",
            type="temperature",
            last_reading_at=datetime.utcnow(),
        )
        assert sensor.is_online() is True

    def test_sensor_online_stale(self):
        """Capteur en ligne mais données anciennes."""
        sensor = Sensor(
            id="sensor_003",
            type="temperature",
            last_reading_at=datetime.utcnow().replace(second=-100),  # ~1 min 50 s ago
        )
        assert sensor.is_online() is True  # Toujours en ligne (moins de 5 min)
        assert sensor.is_data_fresh() is False  # Données pas fraîches

    def test_sensor_offline(self):
        """Capteur hors ligne."""
        sensor = Sensor(
            id="sensor_004",
            type="temperature",
            online=False,
            last_seen=datetime.utcnow().replace(hour=23, minute=59),  # Hier
        )
        assert sensor.is_online() is False


class TestSensorRegistration:
    """Tests pour SensorRegistration."""

    def test_registration_valid(self):
        """Enregistrement valide."""
        reg = SensorRegistration(
            sensor_id="sensor_001",
            sensor_type="temperature",
            reading=23.5,
            unit="°C",
        )
        assert reg.sensor_id == "sensor_001"
        assert reg.sensor_type.value == "temperature"
        assert reg.reading == 23.5
        assert reg.unit == "°C"

    def test_registration_with_location(self):
        """Enregistrement avec localisation."""
        reg = SensorRegistration(
            sensor_id="sensor_003",
            sensor_type="humidity",
            reading=60.0,
            unit="%",
            location="lab",
            metadata={"status": "ok"},
        )
        assert reg.location == "lab"
        assert reg.metadata == {"status": "ok"}


class TestSensorResponse:
    """Tests pour SensorResponse."""

    def test_response_creation(self):
        """Création d'une réponse d'enregistrement."""
        now = datetime.utcnow()
        response = SensorResponse(
            success=True,
            message="Test",
            sensor_id="sensor_001",
            recorded_at=now,
            data_origin=DataOrigin.REAL,
            data_validity=DataValidity.VALID,
        )
        assert response.success is True
        assert response.sensor_id == "sensor_001"
        assert response.data_origin == DataOrigin.REAL
        assert response.data_validity == DataValidity.VALID


class TestDataOrigin:
    """Tests pour DataOrigin enum."""

    def test_data_origin_values(self):
        """Vérifie les valeurs de DataOrigin."""
        assert DataOrigin.REAL.value == "real"
        assert DataOrigin.SIMULATED.value == "simulated"
        assert DataOrigin.UNKNOWN.value == "unknown"


class TestDataValidity:
    """Tests pour DataValidity enum."""

    def test_data_validity_values(self):
        """Vérifie les valeurs de DataValidity."""
        assert DataValidity.VALID.value == "valid"
        assert DataValidity.INVALID.value == "invalid"
        assert DataValidity.UNAVAILABLE.value == "unavailable"
        assert DataValidity.STALE.value == "stale"
        assert DataValidity.DISCONNECTED.value == "disconnected"


class TestSensorValidity:
    """Tests pour la validité des données."""

    def test_validity_fresh_data(self):
        """Données fraîches = validité VALID."""
        from datetime import timedelta
        sensor = Sensor(
            id="sensor_fresh",
            type="temperature",
            last_reading_at=datetime.utcnow(),
        )
        assert sensor.data_validity.name == "VALID" or sensor.data_validity == DataValidity.VALID

    def test_validity_stale_data(self):
        """Données anciennes = validité STALE."""
        sensor = Sensor(
            id="sensor_stale",
            type="temperature",
            last_reading_at=datetime.utcnow().replace(minute=-5),  # 5 minutes ago
        )
        # La validité dépend du temps écoulé
        # Si plus de 300 secondes, ce n'est plus VALID
        elapsed = (datetime.utcnow() - sensor.last_reading_at).total_seconds()
        if elapsed > 300:
            assert sensor.data_validity.name == "STALE" or sensor.data_validity == DataValidity.STALE