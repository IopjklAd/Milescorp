# MILES_FIRMWARE — Contrat JSON des capteurs (version 1.0)

## Endpoint
`GET /api/sensors`

## Format de réponse

```json
{
  "schema_version": "1.0",
  "firmware": "MILES_FIRMWARE 0.1.0-dev.1",
  "device_id": "esp32_example",
  "boot_id": "example_boot",
  "uptime_ms": 125000,
  "sensors": [
    {
      "id": "distance_01",
      "type": "distance",
      "online": true,
      "reading": 425,
      "unit": "mm",
      "validity": "valid",
      "sequence": 62,
      "sampled_at_ms": 124000,
      "age_ms": 1000,
      "error": null
    },
    {
      "id": "button_01",
      "type": "binary",
      "online": true,
      "reading": 0,
      "unit": "1",
      "validity": "valid",
      "sequence": 251,
      "sampled_at_ms": 124950,
      "age_ms": 50,
      "error": null
    }
  ]
}
```

## Champs racine

| Champ | Type | Description |
|-------|------|-------------|
| `schema_version` | string | Version du contrat ("1.0") |
| `firmware` | string | Nom et version du firmware |
| `device_id` | string | Identifiant stable de l'appareil (adresse MAC) |
| `boot_id` | string | Identifiant distinct à chaque démarrage |
| `uptime_ms` | integer | Temps de fonctionnement en millisecondes |
| `sensors` | array | Liste des capteurs |

## Champs par capteur

| Champ | Type | Description |
|-------|------|-------------|
| `id` | string | Identifiant du capteur (ex: "distance_01", "button_01") |
| `type` | string | Type de capteur ("distance", "binary") |
| `online` | boolean | Le capteur est-il en ligne |
| `reading` | number\|null | Valeur de la mesure (null si invalide/indisponible) |
| `unit` | string | Unité de mesure ("mm", "1", "°C", etc.) |
| `validity` | string | Validité (voir ci-dessous) |
| `sequence` | integer | Numéro de séquence stable |
| `sampled_at_ms` | integer | Horodatage de l'acquisition (millis()) |
| `age_ms` | integer | Âge de la mesure en millisecondes |
| `error` | string\|null | Message d'erreur (null si pas d'erreur) |

## Validités possibles

| Valeur | Signification |
|--------|---------------|
| `valid` | Mesure valide, dans les bornes |
| `invalid` | Mesure disponible mais invalide (hors bornes, statut erreur) |
| `unavailable` | Capteur indisponible (pas de mesure depuis le dernier cycle) |
| `stale` | Mesure périmée (trop ancienne) |
| `disconnected` | Capteur déconnecté |

## Règles

- **Identité stable de l'appareil** : `device_id` basé sur l'adresse MAC
- **Identifiant de démarrage distinct** : `boot_id` unique à chaque démarrage
- **Séquences stables** : `sequence` incrémenté pour chaque acquisition identique
- **Temps monotone robuste** : `uptime_ms` et `sampled_at_ms` basés sur `millis()` (gère le débordement)
- **Valeurs nulles gérées** : `reading` et `error` peuvent être `null`
- **Aucun horodatage UTC inventé** : seuls les temps relatifs (millis()) sont utilisés
- **Aucun NaN ni Infinity** dans le JSON
- **Aucun renouvellement artificiel de fraîcheur** lors des requêtes HTTP : `age_ms` est calculé au moment de la réponse, pas modifié par la requête
- **Contrat versionné** : `schema_version` permet l'évolution future

## Provenance

La provenance réelle sera attribuée ultérieurement par le fournisseur Python (MILES_API) après validation physique. Dans cette version du firmware, toutes les données sont marquées avec leur validité locale (`valid`/`invalid`/`unavailable`) sans prétendre à une provenance physique vérifiée.
