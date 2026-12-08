# Mission M-039 — Design des routes API pour l'intégration des capteurs

## Objectif

Proposer les routes nécessaires à l'intégration des capteurs dans MILES_API v0.1.1.
Ne pas implémenter ces routes pendant l'endurance.

Les contrats suivants sont documentés sur la base du code actuel et des besoins d'intégration futurs.
Aucune nouvelle route n'est ajoutée dans le code en cours d'exécution.

---

## 1. Routes existantes (inchangées)

Ces routes sont déjà présentes dans MILES_API v0.1.1 et ne doivent pas être modifiées :

| Route | Méthode | Description | Modèle |
|-------|---------|-------------|--------|
| `GET /api/v1/health` | Santé API + état ESP32 | Voir M037_SECURITY_AUDIT.md | `HealthResponse` |
| `GET /api/v1/system/status` | État global | Voir M037_SECURITY_AUDIT.md | `SystemStatus` |
| `GET /api/v1/esp32/health` | Santé ESP32 | Voir M037_SECURITY_AUDIT.md | `ESP32Health` |
| `GET /api/v1/esp32/status` | État détaillé ESP32 | Voir M037_SECURITY_AUDIT.md | `ESP32Status` |
| `GET /api/v1/esp32/ping` | Mesure latence | Voir M037_SECURITY_AUDIT.md | JSON dict |
| `GET /api/v1/esp32/telemetry` | Télémétrie ESP32 | Voir M037_SECURITY_AUDIT.md | `ESP32Telemetry` |

---

## 2. Routes proposées pour l'intégration des capteurs

### 2.1 Route POST /api/v1/sensors

**Entrées** :
```json
{
  "sensor_id": "sensor_001",          // Identifiant unique du capteur
  "sensor_type": "temperature",       // Type de capteur (temperature, humidity, etc.)
  "reading": 23.5,                    // Valeur mesurée
  "unit": "°C",                       // Unité de mesure
  "location": "room_1",               // Emplacement du capteur
  "metadata": {"status": "ok"}       // Métadonnées optionnelles
}
```

**Sorties** :
```json
{
  "success": true,
  "message": "Mesure enregistrée avec succès",
  "sensor_id": "sensor_001",
  "recorded_at": "2026-12-08T10:30:00Z",
  "storage_location": "/opt/miles-api/data/miles.db"
}
```

**Codes d'erreur** :
- `400` : Données invalides (champ manquant, unité non reconnue)
- `409` : Capteur en double (déjà existant dans la base)

**Objectif** : Enregistrer une mesure de capteur dans la base de données SQLite.

---

### 2.2 Route GET /api/v1/sensors

**Entrées** : Aucune (optionnel : `?sensor_id=sensor_001` ou `?type=temperature`)

**Sorties** :
```json
{
  "sensors": [
    {
      "id": "sensor_001",
      "type": "temperature",
      "last_reading": 23.5,
      "last_reading_at": "2026-12-08T10:30:00Z",
      "unit": "°C",
      "location": "room_1",
      "total_measurements": 42
    }
  ],
  "total": 1
}
```

**Codes d'erreur** : `200` avec tableau vide si aucun capteur n'est enregistré.

---

### 2.3 Route GET /api/v1/sensors/:id

**Entrées** : `sensor_id` dans l'URL

**Sorties** :
```json
{
  "sensor": {
    "id": "sensor_001",
    "type": "temperature",
    "last_reading": 23.5,
    "last_reading_at": "2026-12-08T10:30:00Z",
    "unit": "°C",
    "location": "room_1",
    "total_measurements": 42
  }
}
```

**Codes d'erreur** :
- `404` : Capteur introuvable

---

### 2.4 Route GET /api/v1/sensors/type/:type

**Entrées** : `type` dans l'URL (ex: `temperature`, `humidity`)

**Sorties** :
```json
{
  "sensors": [...],
  "type": "temperature",
  "total": 1
}
```

---

## 3. Contrats de données détaillés

### 2.5 Modèle Sensor (Pydantic)

```python
from pydantic import BaseModel, Field

class Sensor(BaseModel):
    id: str = Field(..., identifiant unique du capteur)
    type: str = Field(..., type de capteur (temperature, humidity, pressure, etc.))
    last_reading: float = Field(None, dernière mesure prise)
    last_reading_at: datetime = Field(None, horodatage de dernière mesure)
    unit: str = Field(..., unité de mesure)
    location: str = Field(None, emplacement du capteur)
    metadata: dict = Field({}, métadonnées optionnelles)
    total_measurements: int = Field(0, compteur de mesures totales)
    
    class Config:
        validate_assignment = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
```

---

### 2.6 Modèle SensorRegistration (Inscription)

```python
class SensorRegistration(BaseModel):
    sensor_id: str = Field(..., identifiant unique obligatoire)
    sensor_type: str = Field(..., type de capteur obligatoire)
    reading: float = Field(..., valeur numérique mesurée)
    unit: str = Field(..., unité obligatoire, exemple: "°C", "hPa", "m")
    location: str = Field(None, localisation du capteur, optionnel)
    metadata: dict = Field({}, métadonnées optionnelles, exemple: {"status": "ok"})
```

---

### 2.7 Modèle SensorResponse (Réponse d'enregistrement)

```python
class SensorResponse(BaseModel):
    success: bool = True
    message: str = "Mesure enregistrée avec succès"
    sensor_id: str
    recorded_at: datetime
    storage_location: str = "/opt/miles-api/data/miles.db"
```

---

## 3. Gestion des capteurs indisponibles

### 3.1 Schéma SensorStatus

```json
{
  "sensor_id": "sensor_001",
  "online": false,          // Indicateur de disponibilité
  "last_seen": "2026-12-08T10:00:00Z",  // Dernier horodatage visible
  "last_error": "Capteur déconnecté", // Description de l'erreur
  "consecutive_failures": 5,  // Nombre d'échécs consécutifs
  "type": "temperature",
  "unit": "°C"
}
```

**Logique** :
- `online : false` : Capteur déconnecté ou non joignable
- `consecutive_failures` : Incrémenté à chaque échec, réinitialisé à 0 dès qu'une mesure réussie est enregistrée
- `last_seen` : Horodatage du dernier succès (même si online est false, peut être le dernier succès précédent)

---

## 4. Gestion des valeurs invalides

### 4.1 Schéma ValidationRésultat

```json
{
  "is_valid": false,
  "reason": "unité_non_reconnue",
  "expected_units": ["°C", "hPa", "m"],
  "received_unit": "mm",
  "suggested_action": "Vérifier la configuration du capteur ou convertir l'unité",
  "retry_allowed": true
}
```

**Règles de validation** :
1. L'unité doit être dans la liste des unités reconnues (`UNITS_RECOGNIZED`).
2. La valeur numérique doit être dans des bornes raisonnables selon le type de capteur (ex: température entre -50°C et +100°C).
3. Si le capteur est en ligne mais renvoie une valeur hors limites, journaliser comme anomalie mais tout de même enregistrer la mesure (ne pas bloquer l'API).

---

## 5. Gestion des capteurs en doublon

### 4.1 Détection

Lorsqu'une tentative d'enregistrement est faite avec un `sensor_id` déjà existant :

**Comportement** :
- **Option A (Erreur)** : Retourner `409 Conflict` avec message "Capteur déjà existant".
- **Option B (Mise à jour)** : Mettre à jour la dernière mesure et le compteur `total_measurements`.

**Recommandation** : L'Option B est préférable pour un déploiement où les capteurs peuvent être repositionnés ou remplacés fréquemment. L'Option A est préférable si chaque capteur a une identité unique et ne doit pas être remplacée.

**Point de décision** : À définir lors de la première implémentation, selon le cas d'usage.

---

## 5. Versionnage des contrats

| Version | Date | Modifications |
|---------|------|----------------|
| v1.0 | 2026-12-08 | Contrats initiaux pour l'intégration capteurs |
| v1.1 | À définir | Ajout de nouveaux champs ou routes |
| v2.0 | À définir | Modifications majeures (nouvelle architecture) |

**Toute modification de contrat doit** :
1. Incrémenter le numéro de version.
2. Être documentée dans ce fichier.
3. Être signalée aux consommateurs de l'API (éventuellement via un point de terminaison `/api/v1/contracts` en lecture seule).

---

## 6. Sécurité

### 5.1 Limitation de taux (Rate Limiting)

**Recommandation** : Appliquer un rate limiting de 100 requêtes/minute par IP pour les routes d'enregistrement de capteurs (`POST /api/v1/sensors`) afin d'éviter les abus ou les floods de données.

### 5.2 Validation d'entrée

**Toutes les entrées utilisateur** (via `POST /api/v1/sensors`) doivent être validées via le modèle Pydantic `SensorRegistration` avant tout traitement. Toute entrée non valide doit retourner `422 Unprocessable Entity` avec les détails des erreurs.

### 5.3 Pas d'exposition Internet

**Rappel** : L'API MILES_API n'est pas conçue pour être exposée sur Internet.
- Écoute locale par défaut (`127.0.0.1:8000`).
- L'accès distant n'est pas prévu dans la version v0.1.1.
- Toute exposition sur un réseau local doit passer par un VPN ou un tunnel SSH.

---

## 6. Synthèse des nouvelles routes

| Route | Méthode | Entrées | Sorties | Statut |
|-------|---------|---------|---------|--------|
| `POST /api/v1/sensors` | Enregistrement mesure | `SensorRegistration` | `SensorResponse` | **Proposé** |
| `GET /api/v1/sensors` | Lister capteurs | Aucun | `SensorListResponse` | **Proposé** |
| `GET /api/v1/sensors/{id}` | Détails capteur | `sensor_id` | `SensorDetailResponse` | **Proposé** |
| `GET /api/v1/sensors/type/:type` | Filtrer par type | `type` | `SensorTypeListResponse` | **Proposé** |

**Statut** : Toutes les routes sont **proposées** mais **non implémentées** dans MILES_API v0.1.1 en cours d'endurance. Elles seront ajoutées après l'endurance et l'intégration des capteurs.

---
*Document généré dans le cadre de la mission M-039. Ces routes sont documentées pour planification future et ne modifient pas le code applicatif en cours.*