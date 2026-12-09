import math
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from app.models.sensor import DataOrigin, DataValidity, Sensor, SensorType


class BaseProvider(ABC):
    """Interface générique pour tous les providers de données capteurs."""

    def __init__(self) -> None:
        self.name: str = self.__class__.__name__
        self.last_error: Optional[str] = None
        self.consecutive_failures: int = 0
        self.is_active: bool = True

    @property
    @abstractmethod
    def supported_sensor_types(self) -> tuple:
        """Types de capteurs pris en charge par this provider."""
        pass

    @property
    def is_simulated(self) -> bool:
        """True si this provider est en mode simulation (par défaut)."""
        return False

    @property
    def data_origin(self) -> DataOrigin:
        """Origine des données fournie par this provider."""
        return DataOrigin.UNKNOWN

    def get_sensor(self, sensor_id: str) -> Optional[Sensor]:
        """Récupère l'état d'un capteur par son ID."""
        raise NotImplementedError

    def get_measurement(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        """Récupère une mesure pour un capteur donné."""
        raise NotImplementedError

    def update_sensor_state(self, sensor_id: str, online: bool,
                          error: Optional[str] = None) -> Sensor:
        """Met à jour l'état d'un capteur."""
        raise NotImplementedError

    def get_all_sensors(self) -> Dict[str, Sensor]:
        """Récupère l'état de tous les capteurs connus."""
        raise NotImplementedError

    def health_check(self) -> Dict[str, Any]:
        """Effectue un contrôle de santé du provider."""
        return {
            "provider": self.name,
            "is_active": self.is_active,
            "consecutive_failures": self.consecutive_failures,
            "last_error": self.last_error,
            "is_simulated": self.is_simulated,
            "data_origin": self.data_origin.value
        }

    def reset(self) -> None:
        """Remet le provider à son état initial."""
        self.consecutive_failures = 0
        self.last_error = None
        self.is_active = True


class SimulatedProvider(BaseProvider):
    @property
    def supported_sensor_types(self) -> tuple:
        return tuple(SensorType)

    """Provider de simulation pour les tests et le développement."""

    @property
    def is_simulated(self) -> bool:
        return True

    @property
    def data_origin(self) -> DataOrigin:
        return DataOrigin.SIMULATED

    def __init__(self, sensors_config: Optional[Dict] = None) -> None:
        super().__init__()
        self.sensors_config = sensors_config or {}
        self._sensors: Dict[str, Sensor] = {}
        self._measurements: Dict[str, list] = {}
        self._initialize_default_sensors()

    def _initialize_default_sensors(self) -> None:
        """Initialise des capteurs de simulation par défaut."""
        # Capteur ESP32 par défaut
        esp32_sensor = Sensor(
            id="esp32_default",
            type="generic",
            online=True,
            last_seen=datetime.now(timezone.utc),
            consecutive_failures=0,
            last_reading_origin=DataOrigin.SIMULATED,
            last_reading=22.5,
            last_reading_at=datetime.now(timezone.utc),
            last_reading_validity=DataValidity.VALID,
            unit="°C",
            location="room_1"
        )
        self._sensors["esp32_default"] = esp32_sensor
        self._measurements["esp32_default"] = [{
            "timestamp_utc": esp32_sensor.last_reading_at.isoformat(),
            "reading": esp32_sensor.last_reading,
            "unit": "\u00b0C",
            "data_origin": DataOrigin.SIMULATED.value,
            "data_validity": DataValidity.VALID.value
        }]

    def get_sensor(self, sensor_id: str) -> Optional[Sensor]:
        """Récupère l'état d'un capteur par son ID."""
        return self._sensors.get(sensor_id)

    def get_measurement(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        """Récupère une mesure pour un capteur donné."""
        measurements = self._measurements.get(sensor_id, [])
        if not measurements:
            return None
        # Retourne la mesure la plus récente
        latest = measurements[-1]
        return {
            "sensor_id": sensor_id,
            "timestamp_utc": latest.get("timestamp_utc"),
            "elapsed_s": latest.get("elapsed_s"),
            "reading": latest.get("reading"),
            "unit": latest.get("unit"),
            "rssi": latest.get("rssi"),
            "free_heap": latest.get("free_heap"),
            "uptime": latest.get("uptime"),
            "data_origin": self.data_origin.value,
            "simulated": True,
            "data_validity": latest.get("data_validity", "unavailable")
        }

    def update_sensor_state(
        self,
        sensor_id: str,
        online: bool,
        error: Optional[str] = None
    ) -> Sensor:

        sensor = self._sensors.get(sensor_id)
        now = datetime.now(timezone.utc)

        if sensor is None:
            sensor = Sensor(
                id=sensor_id,
                type=SensorType.GENERIC,
                online=online,
                consecutive_failures=0,
                last_seen=None
            )

        values = sensor.model_dump()
        values["online"] = online
        values["updated_at"] = now

        if error:
            values["consecutive_failures"] = (
                sensor.consecutive_failures + 1
            )
            values["last_error"] = error
        elif online:
            values["consecutive_failures"] = 0
            values["last_error"] = None

        if online:
            values["last_seen"] = now

        candidate = Sensor.model_validate(values)
        self._sensors[sensor_id] = candidate

        return candidate

    def get_all_sensors(self) -> Dict[str, Sensor]:
        """Récupère l'état de tous les capteurs connus."""
        return self._sensors.copy()

    def add_measurement(self, sensor_id: str, measurement: Dict[str, Any]) -> None:
        sensor = self._sensors.get(sensor_id)
        if sensor is None:
            raise ValueError("Unknown sensor")

        unit = measurement.get("unit")

        supported_units = {
            "\u00b0C", "\u00b0F", "K",
            "%", "%RH",
            "Pa", "hPa", "kPa",
            "dBm", "dB",
            "ms", "s",
            "V", "mV", "A", "mA",
            "W", "mW",
            "m", "cm", "mm",
            "lux", "ppm", "Hz",
            "B", "count", "1"
        }

        if not isinstance(unit, str) or unit not in supported_units:
            raise ValueError("Invalid or unsupported unit")

        units_by_type = {
            SensorType.TEMPERATURE: {"\u00b0C", "\u00b0F", "K"},
            SensorType.HUMIDITY: {"%", "%RH"},
            SensorType.PRESSURE: {"Pa", "hPa", "kPa"}
        }

        allowed_units = units_by_type.get(sensor.type)

        if allowed_units is not None and unit not in allowed_units:
            raise ValueError("Unit incompatible with sensor type")

        reading = measurement.get("reading")

        if isinstance(reading, bool) or not isinstance(reading, (int, float)):
            raise ValueError("Invalid numeric reading")

        if not math.isfinite(reading):
            raise ValueError("Non-finite reading")

        timestamp = measurement.get("timestamp_utc")

        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        if not isinstance(timestamp, datetime):
            raise ValueError("Invalid timestamp")

        if timestamp.utcoffset() is None:
            raise ValueError("Timezone required")

        timestamp = timestamp.astimezone(timezone.utc)

        validity = DataValidity(
            measurement.get("data_validity", "unavailable")
        )

        candidate = Sensor.model_validate({
            **sensor.model_dump(),
            "last_reading": reading,
            "last_reading_at": timestamp,
            "last_reading_origin": DataOrigin.SIMULATED,
            "last_reading_validity": validity,
            "updated_at": datetime.now(timezone.utc)
        })

        clean = dict(measurement)
        clean["timestamp_utc"] = timestamp.isoformat()
        clean["data_origin"] = DataOrigin.SIMULATED.value
        clean["data_validity"] = validity.value

        history = self._measurements.get(sensor_id, [])

        for existing in history:
            if existing["timestamp_utc"] == clean["timestamp_utc"]:
                if all(
                    existing.get(key) == clean.get(key)
                    for key in ("reading", "unit", "data_validity", "data_origin")
                ):
                    return
                raise ValueError("Conflicting measurement timestamp")

        ordered = sorted(
            history + [clean],
            key=lambda item: datetime.fromisoformat(item["timestamp_utc"])
        )

        self._measurements[sensor_id] = ordered[-1000:]

        if sensor.last_reading_at is None or timestamp >= sensor.last_reading_at:
            self._sensors[sensor_id] = candidate

    def set_sensor_config(
        self,
        sensor_id: str,
        **kwargs
    ) -> None:

        allowed_fields = {
            "type", "location", "metadata"
        }

        unknown = set(kwargs) - allowed_fields

        if unknown:
            raise ValueError(
                f"Unsupported configuration fields: {unknown}"
            )

        sensor = self._sensors.get(sensor_id)

        if sensor is None:
            values = {
                "id": sensor_id,
                "type": SensorType.GENERIC,
                "online": False
            }
        else:
            values = sensor.model_dump()

        values.update(kwargs)
        values["updated_at"] = datetime.now(timezone.utc)

        candidate = Sensor.model_validate(values)

        self._sensors[sensor_id] = candidate

    def health_check(self) -> Dict[str, Any]:
        """Effectue un contrôle de santé étendu du provider de simulation."""
        base = super().health_check()
        base.update({
            "total_sensors": len(self._sensors),
            "simulated": True,
            "sensor_types": {sid: s.type for sid, s in self._sensors.items()},
            "measurement_counts": {sid: len(ms) for sid, ms in self._measurements.items()}
        })
        return base
