from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import datetime, timezone
from typing import Optional, Dict, Literal
from enum import Enum


class DataOrigin(str, Enum):
    """Source des données - doit être séparé de l'état de validité."""
    REAL = "real"      # Données provenant de capteur physique
    SIMULATED = "simulated"  # Données de simulation
    UNKNOWN = "unknown"  # Source indéterminée


class DataValidity(str, Enum):
    """État de validité des données."""
    VALID = "valid"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"
    STALE = "stale"
    DISCONNECTED = "disconnected"


class SensorType(str, Enum):
    """Types de capteurs supportés."""
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    PRESSURE = "pressure"
    DISTANCE = "distance"
    BINARY = "binary"
    # Types génériques
    GENERIC = "generic"


class Sensor(BaseModel):
    """Modèle complet d'un capteur MILES."""
    id: str = Field(..., description="Identifiant unique du capteur")
    type: SensorType = Field(..., description="Type de capteur")
    location: Optional[str] = Field(None, description="Emplacement du capteur")
    metadata: Dict = Field({}, description="Métadonnées optionnelles")

    # Dernière mesure
    last_reading: Optional[float] = Field(None, description="Dernière mesure prise")
    last_reading_at: Optional[datetime] = Field(None, description="Horodatage dernière mesure")
    last_reading_origin: Optional[DataOrigin] = Field(None, description="Origine de la mesure")
    last_reading_validity: DataValidity = Field(DataValidity.UNAVAILABLE, description="Validité de la mesure")

    # État du capteur
    online: bool = Field(True, description="Indicateur disponibilité actuelle")
    consecutive_failures: int = Field(0, description="Échecs consécutifs")
    last_error: Optional[str] = Field(None, description="Last sensor error")
    last_seen: Optional[datetime] = Field(None, description="Dernier horodatage visible")

    # Métadonnées de schema
    schema_version: str = Field("v1.0", description="Version du schéma")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Date de création")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Dernière mise à jour")

    model_config = ConfigDict(
        validate_assignment=True
    )

    @field_validator(
        "last_seen",
        "last_reading_at",
        "created_at",
        "updated_at"
    )
    @classmethod
    def validate_timestamp(cls, value):
        if value is None:
            return None

        if value.utcoffset() is None:
            raise ValueError("Timezone required")

        value = value.astimezone(timezone.utc)

        if value > datetime.now(timezone.utc):
            raise ValueError("Future timestamp")

        return value

    def is_online(self) -> bool:
        """Vérifie si le capteur est considéré en ligne."""
        return self.online and self.last_seen is not None and 0 <= (
            datetime.now(timezone.utc) - self.last_seen
        ).total_seconds() < 300  # 5 minutes de fraîcheur

    def is_data_fresh(self) -> bool:
        """Vérifie si les données de dernière mesure sont fraîches."""
        if self.last_reading_at is None:
            return False
        return 0 <= (datetime.now(timezone.utc) - self.last_reading_at).total_seconds() < 300


class SensorRegistration(BaseModel):
    """Modèle d'enregistrement d'une nouvelle mesure de capteur."""
    sensor_id: str = Field(..., description="Identifiant unique obligatoire")
    sensor_type: SensorType = Field(..., description="Type de capteur obligatoire")
    reading: float = Field(..., description="Valeur numérique mesurée")
    unit: str = Field(..., description="Unité obligatoire, exemple: \"°C\", \"hPa\", \"m\"")
    location: Optional[str] = Field(None, description="Localisation du capteur, optionnel")
    metadata: Dict = Field({}, description="Métadonnées optionnelles, exemple: {\"status\": \"ok\"}")
    data_origin: DataOrigin = Field(DataOrigin.UNKNOWN, description="Origine des données (à préciser selon le mode : real/simulated/unknown)")
    data_validity: DataValidity = Field(DataValidity.VALID, description="Validité des données")


class SensorResponse(BaseModel):
    """Modèle de réponse après enregistrement d'une mesure."""
    success: bool = True
    message: str = "Mesure enregistrée avec succès"
    sensor_id: str
    recorded_at: datetime
    storage_location: str = "/opt/miles-api/data/miles.db"
    data_origin: DataOrigin
    data_validity: DataValidity


class SensorStatus(BaseModel):
    """Modèle d'état individuel du capteur."""
    sensor_id: str
    online: bool
    last_seen: datetime
    last_error: Optional[str] = None
    consecutive_failures: int
    type: SensorType
    unit: str
    data_origin: DataOrigin
    last_reading: Optional[float] = None
    last_reading_at: Optional[datetime] = None


class SensorHealth(BaseModel):
    """Santé globale du système de capteurs."""
    total_sensors: int
    online_sensors: int
    unavailable_sensors: int
    stale_sensors: int
    average_consecutive_failures: float