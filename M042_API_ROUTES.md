# Mission M-042 — Documentation des routes API MILES_API v0.2.0

## Objectif

Documenter les nouvelles routes API implémentées pour l'intégration des capteurs dans MILES_API v0.2.0.

## 1. Nouveaux endpoints

Tous les endpoints sont préfixés par `/api/v1/sensors`.

### 1.1 GET /api/v1/sensors

**Description** : Lister tous les capteurs enregistrés avec leur état.

**Paramètres de requête optionnels** :
- `origin` : Filtrer par origine des données (`real`, `simulated`, `unknown`)

**Réponse réussie (200)** :
```json
{
  "sensors": [
    {
      "id": "esp32_default",
      "type": "generic",
      "last_reading": 22.5,
      "last_reading_at": "2026-12-08T08:30:15Z",
      "unit": "°C",
      "location": "room_1",
      "total_measurements": 42,
      "online": true,
      "data_origin": "real",
      "consecutive_failures": 0,
      "schema_version": "v1.1"
    }
  ],
  "total": 1,
  "data_origin": "real"
}
```

**Codes d'erreur** :
- `200` avec tableau vide si aucun capteur n'est enregistré

### 1.2 GET /api/v1/sensors/{sensor_id}

**Description** : Retourner les détails d'un capteur spécifique.

**Paramètres de chemin** :
- `sensor_id` : Identifiant unique du capteur (ex: "esp32_default")

**Réponse réussie (200)** :
```json
{
  "sensor": {
    "id": "esp32_default",
    "type": "generic",
    "last_reading": 22.5,
    "last_reading_at": "2026-12-08T08:30:15Z",
    "unit": "°C",
    "location": "room_1",
    "online": true,
    "data_origin": "real",
    "consecutive_failures": 0,
    "schema_version": "v1.1",
    "last_seen": "2026-12-08T08:30:10Z"
  },
  "last_measurement": {
    "value": 22.5,
    "unit": "°C",
    "timestamp_utc": "2026-12-08T08:30:15Z",
    "data_origin": "real",
    "data_validity": "valid"
  },
  "measurement_history": [...],
  "sensor_config": {
    "location": "room_1",
    "unit": "°C",
    "schema_version": "v1.1"
  },
  "is_stale": false
}
```

**Codes d'erreur** :
- `404` : Capteur introuvable

### 1.3 GET /api/v1/sensors/{sensor_id}/last

**Description** : Retourner la dernière mesure disponible pour un capteur.

**Réponse réussie (200)** :
```json
{
  "sensor_id": "esp32_default",
  "value": 22.5,
  "unit": "°C",
  "timestamp_utc": "2026-12-08T08:30:15Z",
  "data_origin": "real",
  "data_validity": "valid"
}
```

**Codes d'erreur** :
- `404` : Aucune mesure disponible pour ce capteur

### 1.4 GET /api/v1/sensors/{sensor_id}/history

**Description** : Retourner l'historique des mesures avec pagination et filtres temporels.

**Paramètres de requête** :
- `start` : Date de début (format ISO 8601, optionnel)
- `end` : Date de fin (format ISO 8601, optionnel)
- `limit` : Nombre maximum de mesures (défaut: 50)
- `offset` : Décalage pour pagination (défaut: 0)

**Réponse réussie (200)** :
```json
{
  "sensor_id": "esp32_default",
  "measurements": [
    {
      "id": 1,
      "value": 22.5,
      "unit": "°C",
      "timestamp_utc": "2026-12-08T08:30:15Z",
      "data_origin": "real",
      "data_validity": "valid"
    }
  ],
  "total": 42,
  "limit": 50,
  "offset": 0,
  "has_more": false
}
```

### 1.5 GET /api/v1/sensors/availability

**Description** : Retourner le statut de disponibilité de tous les capteurs.

**Réponse réussie (200)** :
```json
{
  "total_sensors": 1,
  "online_sensors": 1,
  "unavailable_sensors": 0,
  "stale_sensors": 0,
  "detailed": {
    "esp32_default": {
      "online": true,
      "last_seen": "2026-12-08T08:30:10Z",
      "consecutive_failures": 0,
      "data_origin": "real"
    }
  }
}
```

### 1.6 GET /api/v1/sensors/telemetry

**Description** : Retourner des statistiques agrégées sur toutes les mesures.

**Réponse réussie (200)** :
```json
{
  "total_measurements": 42,
  "average_value": 22.3,
  "measurements_by_unit": {
    "°C": 42
  },
  "last_update": "2026-12-08T08:30:15Z"
}
```

## 2. Anciennes routes (inchangées)

Les routes v0.1.1 sont conservées et toujours fonctionnelles :

| Route | Description |
|-------|-------------|
| `GET /api/v1/health` | Santé API + état ESP32 |
| `GET /api/v1/system/status` | État global |
| `GET /api/v1/esp32/health` | Santé ESP32 |
| `GET /api/v1/esp32/status` | État détaillé ESP32 |
| `GET /api/v1/esp32/ping` | Mesure latence |
| `GET /api/v1/esp32/telemetry` | Télémétrie ESP32 |

## 3. Documentation OpenAPI

Les routes sont automatiquement documentées dans l'OpenAPI (Swagger) de l'API :

- **URL** : `/openapi.json`
- **UI** : `/docs` et `/redoc`
- **Tags** : `["sensors"]` pour les nouvelles routes, routes existantes selon leurs tags respectifs

**Exemple de métadonnées OpenAPI pour une route sensor** :
```yaml
/sensors:
  get:
    summary: Lister les capteurs
    tags: ["sensors"]
    parameters:
      - name: origin
        in: query
        schema:
          type: string
          enum: [real, simulated, unknown]
    responses:
      "200":
        description: Liste des capteurs
        content:
          application/json:
            schema:
              type: object
              properties:
                sensors:
                  type: array
                  items:
                    type: object
                    properties:
                      id:
                        type: string
                      type:
                        type: string
                      ...
```

## 4. Codes de réponse HTTP

| Code | Signification |
|------|--------------|
| 200 | Succès - données récupérées |
| 200 (tableau vide) | Succès - aucun capteur/enregistrement trouvé |
| 404 | Capteur introuvable |
| 422 | Erreurs de validation Pydantic (données invalides) |

## 5. Paramètres de filtrage

### 5.1 Par origine des données

Paramètre `origin` (route `GET /api/v1/sensors`) :
- `real` : Uniquement les capteurs avec données réelles
- `simulated` : Uniquement les capteurs avec données de simulation
- `unknown` : Uniquement les capteurs avec origine inconnue

### 5.2 Par type de capteur

Filtrer implicitement via le type affiché dans chaque objet capteur (`type` champ).

### 5.3 Filtres temporels

Routes `GET /api/v1/sensors/{sensor_id}/history` avec :
- `start` : Filtrer les mesures à partir de cette date
- `end` : Filtrer les mesures avant cette date
- `limit` : Limiter le nombre de résultats
- `offset` : Pagination

## 6. Exemples de requêtes cURL

```bash
# Lister tous les capteurs
curl http://127.0.0.1:8000/api/v1/sensors

# Lister les capteurs simulé uniquement
curl "http://127.0.0.1:8000/api/v1/sensors?origin=simulated"

# Détails d'un capteur
curl http://127.0.0.1:8000/api/v1/sensors/esp32_default

# Dernière mesure
curl http://127.0.0.1:8000/api/v1/sensors/esp32_default/last

# Historique avec pagination
curl "http://127.0.0.1:8000/api/v1/sensors/esp32_default/history?limit=10&offset=0"

# Disponibilité générale
curl http://127.0.0.1:8000/api/v1/sensors/availability

# Télémétrie agrégée
curl http://127.0.0.1:8000/api/v1/sensors/telemetry
```