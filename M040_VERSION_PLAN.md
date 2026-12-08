# Mission M-040 — Plan de version MILES API v0.2.0

## Objectif

Analyser les contrats JSON et routes capteurs proposés, et préparer un plan d'implémentation pour une future version v0.2.0.
La version v0.2.0 est une proposition de travail, pas une version déjà approuvée ou publiée.

## 1. Analyse des contrats JSON existants

Les contrats JSON ont été définis dans le cadre de M-039 et couvrent les domaines suivants :

### 1.1 Inventaire des capteurs

| Champ | Type | Description | Fictif |
|-------|------|-------------|--------|
| `id` | String | Identifiant unique du capteur | Non |
| `reference` | String | Référence matériel | Non (certains "À confirmer") |
| `function` | String | Fonction du capteur | Non |
| `interface` | String | Interface de communication | Non |
| `broaching` | String | Brochage documenté | Non |
| `library` | String | Bibliothèque firmware | Non |
| `unit` | String | Unité de mesure | Non |
| `acquisition_frequency` | Fréquence | Fréquence d'acquisition envisagée | Non |
| `state_validation` | Validation | État en ligne/offline, RSSI, free_heap | Non |
| `validation_status` | Statut | "Validé" ou "Non validé" | Non |
| `missing_info` | Information | Informations manquantes à confirmer | Oui (lorsque absentes) |

### 1.2 Mesures

| Champ | Type | Description | Fictif |
|-------|------|-------------|--------|
| `sensor_id` | String | Identifiant du capteur émettrice | Non |
| `timestamp_utc` | ISO 8601 | Horodatage UTC de la mesure | Non |
| `elapsed_s` | Float | Secondes écoulées depuis T0 | Non |
| `api_health_status` | Int Code HTTP | Code statut de la santé API | Non |
| `api_health_latency_ms` | Float | Latence requête API en ms | Non |
| `esp32_status_code` | Int Code HTTP | Code statut ESP32 | Non |
| `esp32_rssi` | Int | Force signal en dBm | Non |
| `esp32_uptime` | String/Int | Uptime du dispositif | Partiellement fictif |
| `esp32_free_heap` | Int | Octets RAM libre | Non |
| `esp32_wifi_channel` | Int | Canal Wi-Fi | Non |
| `api_latency_ms` | Float | Latence HTTP globale | Non |
| `reconnections` | Int | Nombre de reconnexions | Non |
| `missed_deadlines` | Int | Échéances manquées | Non |
| `processing_time_ms` | Float | Temps de traitement | Non |

### 1.3 État individuel (ESP32)

| Champ | Type | Description | Fictif |
|-------|------|-------------|--------|
| `online` | Bool | Indicateur de disponibilité | Non |
| `ip` | String | Adresse IP locale | Non |
| `rssi` | Int | Force signal en dBm | Non |
| `uptime_ms` | Milliseconds | Milliseconds de fonctionnement | Oui (exemple) |
| `free_heap` | Int | Octets RAM libre | Oui (exemple) |
| `request_count` | Int | Nombre total requêtes | Oui (exemple) |
| `reconnect_count` | Int | Reconnexions réussies | Oui (exemple) |
| `reconnect_attempts` | Int | Tentatives de reconnexion | Oui (exemple) |
| `firmware` | String | Version firmware | Non (validé : "MILES_WIFI_TEST v1.2.1") |
| `chip` | String | Modèle processeur | Oui (exemple : "ESP32-S3") |
| `mac_address` | String | Adresse MAC | Oui (fictive) |
| `last_error` | String/Null | Dernier message d'erreur | Non (null = aucun) |
| `last_success` | ISO 8601 | Horodatage dernière succès | Oui (fictif) |
| `last_attempt` | ISO 8601 | Horodatage dernière tentative | Oui (fictif) |

## 2. Routes API proposées pour v0.2.0

### 2.1 Nouvelles routes par rapport à v0.1.1

| Route | Méthode | Entrées | Sorties | Priorité |
|-------|---------|---------|---------|----------|
| `POST /api/v1/sensors` | Enregistrement mesure | `SensorRegistration` | `SensorResponse` | **Haute** |
| `GET /api/v1/sensors` | Lister capteurs | Aucun | `SensorListResponse` | **Haute** |
| `GET /api/v1/sensors/{id}` | Détails capteur | `sensor_id` | `SensorDetailResponse` | **Moyenne** |
| `GET /api/v1/sensors/type/:type` | Filtrer par type | `type` | `SensorTypeListResponse` | **Moyenne** |
| `GET /api/v1/sensors/status/:id` | État capteur | `sensor_id` | `SensorStatus` | **Moyenne** |

### 2.2 Routes existantes (non modifiées)

| Route | Méthode | Description | Statut |
|-------|---------|-------------|--------|
| `GET /api/v1/health` | Santé API + état ESP32 | Identique v0.1.1 | **Conservée** |
| `GET /api/v1/system/status` | État global | Identique v0.1.1 | **Conservée** |
| `GET /api/v1/esp32/health` | Santé ESP32 | Identique v0.1.1 | **Conservée** |
| `GET /api/v1/esp32/status` | État détaillé ESP32 | Identique v0.1.1 | **Conservée** |

## 3. Modules à créer pour v0.2.0

### 2.1 Nouveaux modules logiciels

| Module | Responsabilité | Dépendances |
|--------|----------------|-------------|
| `app/services/sensor_manager.py` | Gestion registre capteurs, enregistrement mesures, état en ligne/offline | `app/models/sensors.py`, `app/services/database.py` |
| `app/models/sensors.py` | Modèle Pydantic Sensor, SensorRegistration, SensorResponse | `pydantic`, `pydantic-settings` |
| `app/routes/sensors.py` | Routes FastAPI : POST, GET, GET:{id}, GET:type | `fastapi`, `app.services.sensor_manager` |
| `app/tools/sensor_discovery.py` | Détection automatique capteurs sur réseau, identification RSSI | `httpx`, `json` |
| `app/middleware/rate_limit.py` | Rate limiting sur routes d'enregistrement | `slowapi` ou implémentation personnalisée |

### 2.2 Modifications de modules existants

| Module | Changements | Impact |
|--------|-------------|--------|
| `app/main.py` | Ajout de `sensor_manager` au lifespan | **Faible** |
| `app/config.py` | Ajout de `SENSORS_ENABLED`, `SENSOR_POLL_INTERVAL` | **Faible** |
| `app/services/database.py` | Nouvelle table `sensor_readings` ou extension | **Moyenne** (migration SQLite) |
| `app/security/validator.py` | Valideurs supplémentaires pour données capteurs | **Faible** |

## 3. Modèle de données étendu (Pydantic)

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict

class Sensor(BaseModel):
    id: str = Field(..., identifiant unique du capteur)
    type: str = Field(..., type de capteur - temperature, humidity, pressure, etc.)
    last_reading: Optional[float] = Field(None, derniere mesure prise)
    last_reading_at: Optional[datetime] = Field(None, horodatage derniere mesure)
    unit: str = Field(..., unite de mesure - "°C", "hPa", "m", etc.)
    location: Optional[str] = Field(None, emplacement du capteur)
    metadata: Dict = Field({}, metadonnées optionnelles)
    total_measurements: int = Field(0, compteur de mesures totales)
    online: bool = Field(True, indicateur disponibilité actuelle)
    consecutive_failures: int = Field(0, echécs consécutifs)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        validate_assignment = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class SensorRegistration(BaseModel):
    sensor_id: str = Field(..., identifiant unique obligatoire)
    sensor_type: str = Field(..., type de capteur obligatoire)
    reading: float = Field(..., valeur numérique mesurée)
    unit: str = Field(..., unité obligatoire - "°C", "hPa", "m", etc.)
    location: Optional[str] = Field(None, localisation, optionnel)
    metadata: Dict = Field({}, métadonnées optionnelles)

class SensorResponse(BaseModel):
    success: bool = True
    message: str = "Mesure enregistrée avec succès"
    sensor_id: str
    recorded_at: datetime
    storage_location: str = "/opt/miles-api/data/miles.db"

class SensorStatus(BaseModel):
    sensor_id: str
    online: bool
    last_seen: datetime
    last_error: Optional[str] = None
    consecutive_failures: int
    type: str
    unit: str
```

## 4. Migration SQLite vers v0.2.0

### 3.1 Nouvelles tables

| Table | Colonnes clés | Usage |
|-------|---------------|-------|
| `sensor_readings` | `id`, `timestamp`, `sensor_id`, `value`, `unit`, `metadata_json` | Historique mesures capteurs |
| `sensor_config` | `id`, `sensor_id`, `location`, `unit`, `is_active` | Configuration capteurs |
| `sensor_health` | `id`, `sensor_id`, `online`, `last_seen`, `rssi`, `consecutive_failures` | Santé capteurs |

### 3.2 Schéma de migration SQL

```sql
-- Table des mesures capteurs
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    sensor_id TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    metadata_json TEXT,
    FOREIGN KEY (sensor_id) REFERENCES sensors(id)
);

-- Table de configuration capteurs
CREATE TABLE IF NOT EXISTS sensor_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor_id TEXT UNIQUE NOT NULL,
    location TEXT,
    unit TEXT NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Table santé capteurs
CREATE TABLE IF NOT EXISTS sensor_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor_id TEXT UNIQUE NOT NULL,
    online BOOLEAN DEFAULT 1,
    last_seen TEXT NOT NULL,
    rssi INTEGER,
    consecutive_failures INTEGER DEFAULT 0,
    updated_at TEXT DEFAULT (datetime('now'))
);
```

### 3.3 Politique de migration

1. **Versionnée** : Ajouter `PRAGMA user_version=2;` dans la base de données v0.2.0
2. **Données existantes** : Les données dans `system_events`, `esp32_state_changes`, `communication_errors` sont conservées inchangées
3. **Nouveautés** : Les nouvelles tables sont ajoutées sans supprimer les données existantes
4. **Backward compatibility** : L'API v0.1.1 continue de fonctionner avec la base mise à jour (lecture seule sur nouvelles tables)

## 4. Tests nécessaires pour v0.2.0

| Test | Description | Priorité |
|------|-------------|----------|
| `T1` | Intégration sensor_manager avec base de données | **Élevée** |
| `T2` | Endpoint POST /api/v1/sensors avec données valides | **Élevée** |
| `T3` | Endpoint GET /api/v1/sensors - liste complète | **Élevée** |
| `T4` | Gestion capteurs inconnus (404) | **Moyenne** |
| `T5` | Rate limiting sur enregistrement massif | **Moyenne** |
| `T6` | Migration SQLite sans perte de données existantes | **Élevée** |
| `T7` | Vérification backward compatibility v0.1.1 | **Élevée** |
| `T8` | Test d'interruption pendant enregistrement | **Faible** |
| `T9` | Validation unité et plage de valeurs | **Faible** |

## 5. Ordre de développement

1. **Phase 1** (Sprint 1) : Modèles de données (Sensor, SensorRegistration) + routes de base (POST/GET listing)
2. **Phase 2** (Sprint 2) + Base SQLite (table sensor_readings) + endpoint GET/{id}
3. **Phase 3** (Sprint 3) + Rate limiting + endpoint GET/type + health check sensor
4. **Phase 4** (Sprint 4) + Migration SQLite + tests de charge + documentation

## 6. Critères de validation v0.2.0

| Critère | Description | Statut requis |
|---------|-------------|---------------|
| **C1** | Toutes les routes définies dans le contrat fonctionnent | **PASS** |
| **C2** | Données capteurs stockées correctement en SQLite | **PASS** |
| **C3** | API v0.1.1 toujours fonctionnelle (pas de régression) | **PASS** |
| **C4** | Rate limiting empêche les floods de données | **PASS** (seuil configuré) |
| **C5** | Gestion erreur unité inconnue retourne 422 | **PASS** |
| **C6** | Migration SQLite conserve toutes données existantes | **PASS** |
| **C7** | Documentation à jour (README, contrats, API) | **PASS** |

## 7. Dépendances matérielles v0.2.0

| Dépendance | Statut | Note |
|------------|--------|--------|
| ESP32 MILES_WIFI_TEST v1.2.1 | Déjà présent | Communication HTTP existante |
| Nouveaux capteurs | À acquérir | Non définis pour l'instant |
| Base de données SQLite | Déjà présente | Schema étendu |
| Serveur uvicorn | Déjà présent | Version 0.1.1 compatible |
| Environnement Python 3.14+ | Déjà présent | Aucune modification |

## 8. Non inclus dans v0.2.0 (report à future version)

- Interface web de gestion des capteurs
- Détection automatique de capteurs non-MILES
- Visualisation des données en temps réel
- API de abonnement/notification (WebSocket/SSE)
- Authentification des capteurs (clés API, tokens)
- Stockage cloud des données
- Analyse de tendances ou IA sur les mesures

---

**Plan v0.2.0** : Proposition de travail basée sur l'analyse des contrats JSON M-039 et des besoins d'intégration capteurs identifiés. Aucune fonctionnalité n'est implémentée pour le moment sur la version v0.1.1 en cours d'endurance.

*Document généré dans le cadre de la mission M-040. La version v0.2.0 nécessite validation utilisateur et n'est pas une version publiée.*"