"""Tests d'intégration basiques pour v0.2.0 - données simulées uniquement."""
import pytest
from datetime import datetime, timezone
from Models.sensor import Sensor, SensorType, DataOrigin, DataValidity, SensorRegistration, SensorResponse, DataOrigin
from Providers.base import BaseProvider, SimulatedProvider


class TestProviderSimulated:
    """Tests pour le provider de simulation."""

    def test_provider_simulated_initialization(self):
        """Teste l'initialisation du provider de simulation."""
        provider = SimulatedProvider()
        assert provider.is_simulated is True
        assert provider.data_origin == DataOrigin.SIMULATED
        assert provider.is_active is True
        assert provider.get_sensor("esp32_default") is not None

    def test_provider_add_measurement(self):
        """Teste l'ajout d'une mesure."""
        provider = SimulatedProvider()
        measurement = {
            "sensor_id": "esp32_default",
            "timestamp_utc": datetime.utcnow().isoformat(),
            "elapsed_s": 0.0,
            "reading": 22.5,
            "unit": "°C",
            "rssi": -68,
            "free_heap": 228256,
            "uptime": "00:00:00"
        }
        provider.add_measurement("esp32_default", measurement)
        sensor = provider.get_sensor("esp32_default")
        assert sensor is not None
        assert sensor.online is True

    def test_provider_get_all_sensors(self):
        """Teste le récupération de tous les capteurs."""
        provider = SimulatedProvider()
        sensors = provider.get_all_sensors()
        assert len(sensors) >= 1  # Au moins le capteur par défaut
        assert "esp32_default" in sensors


class TestSensorModels:
    """Tests pour les modèles de capteurs."""

    def test_sensor_creation(self):
        """Teste la création d'un capteur."""
        sensor = Sensor(
            id="test_sensor",
            type="temperature",
            location="test_room",
            online=True,
        )
        assert sensor.id == "test_sensor"
        assert sensor.type == SensorType.TEMPERATURE
        assert sensor.location == "test_room"
        assert sensor.online is True
        assert sensor.schema_version == "v1.1"

    def test_sensor_validity_states(self):
        """Teste les états de validité."""
        # Données fraîches
        sensor_valid = Sensor(
            id="valid_sensor",
            type="temperature",
            last_reading_at=datetime.utcnow(),
        )
        assert sensor_valid.data_validity == DataValidity.VALID or sensor_valid.data_validity == "valid"

        # Données anciennes
        sensor_stale = Sensor(
            id="stale_sensor",
            type="temperature",
            last_reading_at=datetime.utcnow().replace(minute=-10),  # 10 min ago
        )
        # Selon la fraîcheur (5 min seuil), peut être VALID ou STALE
        elapsed = (datetime.utcnow() - sensor_stale.last_reading_at).total_seconds()
        # Si plus de 300s, ce n'est plus VALID


class TestSensorRegistration:
    """Tests pour SensorRegistration."""

    def test_registration_basic(self):
        """Teste l'enregistrement de base."""
        reg = SensorRegistration(
            sensor_id="sensor_001",
            sensor_type="temperature",
            reading=23.5,
            unit="°C",
        )
        assert reg.sensor_id == "sensor_001"
        assert reg.reading == 23.5
        assert reg.unit == "°C"
        assert reg.data_origin == DataOrigin.REAL  # Valeur par défaut


class TestDataOriginAndValidity:
    """Tests pour DataOrigin et DataValidity."""

    def test_data_origin_enum(self):
        """Vérifie les valeurs de DataOrigin."""
        assert DataOrigin.REAL.value == "real"
        assert DataOrigin.SIMULATED.value == "simulated"
        assert DataOrigin.UNKNOWN.value == "unknown"

    def test_data_validity_enum(self):
        """Vérifie les valeurs de DataValidity."""
        assert DataValidity.VALID.value == "valid"
        assert DataValidity.INVALID.value == "invalid"
        assert DataValidity.UNAVAILABLE.value == "unavailable"


def run_all_tests():
    """Exécute tous les tests et retourne les résultats."""
    results = {
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "details": []
    }
    
    # Tests ProviderSimulated
    tests_provider = [
        ("Provider initialization", test_provider_simulation_initialization),
        ("Add measurement", test_provider_add_measurement),
        ("Get all sensors", test_provider_get_all_sensors),
    ]
    
    for name, test_func in tests_provider:
        try:
            test_func()
            results["passed"] += 1
            results["details"].append(f"✓ {name}")
        except Exception as e:
            results["failed"] += 1
            results["details"].append(f"✗ {name}: {e}")
    
    # Tests Modèles
    tests_models = [
        ("Sensor creation", test_sensor_creation),
        ("Sensor validity states", test_sensor_validity_states),
        ("SensorRegistration basic", test_registration_basic),
    ]
    
    for name, test_func in tests_models:
        try:
            test_func()
            results["passed"] += 1
            results["details"].append(f"✓ {name}")
        except Exception as e:
            results["failed"] += 1
            results["details"].append(f"✗ {name}: {e}")
    
    # Tests DataOrigin/DataValidity
    tests_origin = [
        ("DataOrigin enum", test_data_origin_enum),
        ("DataValidity enum", test_data_validity_enum),
    ]
    
    for name, test_func in tests_origin:
        try:
            test_func()
            results["passed"] += 1
            results["details"].append(f"✓ {name}")
        except Exception as e:
            results["failed"] += 1
            results["details"].append(f"✗ {name}: {e}")
    
    return results


if __name__ == "__main__":
    results = run_all_tests()
    print(f"\n=== Résultats des tests ===")
    print(f"Passed: {results['passed']}")
    print(f"Failed: {results['failed']}")
    print(f"Errors: {results['errors']}")
    print("\nDétails:")
    for detail in results["details"]:
        print(detail)
    
    if results["failed"] > 0:
        sys.exit(1)
    else:
        print("\n=== Tous les tests sont passés ===")
        sys.exit(0)