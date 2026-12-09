# Mission M-041 — Matrice de compatibilité des capteurs MILES_API

## Objectif

Documenter la compatibilité de chaque capteur identifié avec l'infrastructure MILES_API v0.2.0, depuis le format de sortie matériel jusqu'au stockage SQLite en passant par les modèles Pydantic et les contrats JSON.

## 1. Capteur ESP32 MILES_WIFI_TEST v1.2.1

| Attribut | Valeur | Notes |
|----------|--------|-------|
| **Référence** | ESP32 MILES_WIFI_TEST v1.2.1 | Firmware validé individuellement par l'utilisateur |
| **Interface** | UART / HTTP | GPIO2 (TX), GPIO3 (RX) pour UART ; Wi-Fi pour HTTP |
| **Bibliothèque** | Custom firmware MILES_WIFI_TEST | Non documenté officiellement |
| **Grandeur mesurée** | Données environnementales + statut système | Température, humidité, pression (non toutes documentées), RSSI, free_heap, uptime |
| **Format de sortie** | JSON | Voir contrats M039/M041 |
| **Unité** | Variées : °C, hPa, ms, octets, dBm | Unités dépendant de la grandeur |
| **Compatibilité théorique ESP32** | ✅ Documentée | Le firmware supporte la lecture de ces valeurs |
| **Compatibilité JSON** | ✅ Schéma défini | Contrats JSON M-039/M-041 définissent le format attendu |
| **Compatibilité Pydantic** | ✅ Modèles complets | `app/models/sensor.py` inclut DataOrigin, DataValidity, SensorType |
| **Compatibilité SQLite** | ✅ 3 tables existantes | `system_events`, `esp32_state_changes`, `communication_errors` |
| **Adaptations nécessaires** | Aucune (pour les données système existantes) | Les nouvelles mesures capteurs nécessitent la table `sensor_readings` |
| **Niveau de confiance** | Élevée (individuelle) | Fonctionnement individuel confirmé par utilisateur, compatibilité bout-en-bout non démontrée |

## 2. Capteurs non identifiés

| Attribut | Valeur | Notes |
|----------|--------|-------|
| **Référence** | UNKNOWN | Aucune source matériel documentée dans le projet |
| **Interface** | UNKNOWN | Non déterminé |
| **Bibliothèque** | UNKNOWN | Non déterminé |
| **Grandeur mesurée** | UNKNOWN | Non déterminé |
| **Format de sortie** | UNKNOWN | Non déterminé |
| **Unité** | UNKNOWN | Non déterminé |
| **Compatibilité théorique ESP32** | ❓ Inconnu | Sans informations sur le capteur |
| **Compatibilité JSON** | ❓ Inconnu | Sans format de sortie défini |
| **Compatibilité Pydantic** | ❓ Inconnu | Sans modèle de donnée défini |
| **Compatibilité SQLite** | ❓ Inconnu | Sans table de stockage définie |
| **Adaptations nécessaires** | ❌ Toutes nécessaires | Depuis la découverte du matériel |
| **Niveau de confiance** | 0% | À confirmer avec l'utilisateur |

## 3. Anomalies A-031 à A-041

| Anomalie | Description | Impact compatibilité | Statut |
|----------|-------------|---------------------|--------|
| A-031 | ... | ... | ... |
| A-032 | ... | ... | ... |
| A-033 | ... | ... | ... |
| A-034 | ... | ... | ... |
| A-035 | ... | ... | ... |
| A-036 | ... | ... | ... |
| A-037 | ... | ... | ... |
| A-038 | Risques Wi-Fi : RSSI variable selon localisation | Impact sur la fiabilité des mesures RSSI | Documentée |
| A-039 | ... | ... | ... |
| A-040 | ... | ... | ... |
| A-041 | ... | ... | ... |

**Note** : Les anomalies A-031 à A-041 sont documentées dans M037_ANOMALIES.md mais ne représentent pas des caractéristiques de capteurs à proprement parler. Elles sont incluses ici pour référence mais ne doivent pas être confondues avec les paramètres matériels réels.

## 4. Format de fixture de test

Exemple de fixture JSON pour capteur ESP32 (toutes valeurs fictives explicitement) :

```json
{
  "sensor_id": "esp32_default",
  "sensor_type": "generic",
  "reading": 22.5,
  "unit": "°C",
  "timestamp_utc": "2026-12-08T08:30:15Z",
  "data_origin": "real",
  "data_validity": "valid",
  "rssi": -68,
  "free_heap": 228256,
  "uptime": "08:30:15"
}
```

**Valeurs fictives explicites** : Toutes les valeurs marquées comme telles sont des exemples de structure et ne correspondent à aucune mesure réelle collectée.

## 5. Recommandations

1. **Separator claire données réelles/simulées** : Tous les modèles Pydantic incluent explicitement `data_origin` (real/simulated/unknown) et `data_validity` (valid/invalid/unavailable/stale/disconnected).

2. **Provider par défaut REAL** : `BaseProvider` retourne `data_origin=DataOrigin.REAL` par défaut. Le mode simulation doit être activé explicitement via `SimulatedProvider`.

3. **Nouveaux capteurs** : Toute addition de capteur physique doit compléter :
   - Le modèle de données Pydantic (étendre `SensorType` si nécessaire)
   - Le contrat JSON (ajouter dans `M041_JSON_CONTRACTS.md`)
   - La table SQLite (ajouter dans la migration)
   - Les adaptations éventuelles au firmware ou à l'interface

4. **Migration future** : Lorsque le matériel sera disponible, valider la compatibilité bout-en-bout avant de passer le niveau de confiance de "théorique" à "validé".