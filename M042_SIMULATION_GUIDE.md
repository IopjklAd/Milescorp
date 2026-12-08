# Mission M-042 — Guide de simulation MILES_API v0.2.0

## Objectif

Documenter comment utiliser le mode simulation et les scénarios de test pour MILES_API v0.2.0.

## 1. Mode simulation par défaut

### 1.1 Comportement par défaut

- **Mode simulation DÉSACTIVÉ par défaut**
- Aucune mesure fictive n'est générée en fonctionnement normal
- Le `BaseProvider` retourne `is_simulated=False` et `data_origin=DataOrigin.REAL`
- Pour activer la simulation, utiliser explicitement `SimulatedProvider`

### 1.2 Activation de la simulation

```python
from MILES_API.app.providers.base import SimulatedProvider

# Activer la simulation explicitement
provider = SimulatedProvider()
print(f"Mode simulation: {provider.is_simulated}")  # True
print(f"Origine des données: {provider.data_origin}")  # DataOrigin.SIMULATED
```

### 1.3 Identification de la provenance

Chaque mesure inclut un champ `data_origin` qui indique clairement la source :

| Valeur | Signification |
|--------|--------------|
| `real` | Données provenant d'un capteur physique |
| `simulated` | Données générées par le simulateur |
| `unknown` | Source indéterminée |

**Exemple de mesure avec origine identifiée** :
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

## 2. Scénarios de simulation avancés

Le `SimulatedProvider` supporte les scénarios reproductibles suivants :

### 2.1 Fonctionnement normal

- Génère des mesures plausibles avec des variations réalistes
- Toutes les données ont `data_origin: "simulated"`
- Le capteur reste en ligne indéfiniment
- Exemple :
  ```python
  provider.add_measurement("sensor_1", {
      "timestamp_utc": "2026-12-08T08:30:15Z",
      "elapsed_s": 0.0,
      "reading": 22.5,
      "unit": "°C",
      "rssi": -68,
      "free_heap": 228256,
      "uptime": "00:00:00"
  })
  ```

### 2.2 Mesures invalides

- Certaines mesures ont des valeurs hors bornes
- `data_validity: "invalid"`
- Permet de tester la validation et le rejet des mauvaises données
- Exemple : température supérieure à 100°C ou inférieure à -50°C

### 2.3 Données périmées

- Les mesures ont un horodatage ancien (plus de 5 minutes)
- `is_stale()` retourne `True`
- Permet de tester la détection et l'exclusion des données anciennes
- Le capteur peut rester `online: true` mais avec des données périmées

### 2.4 Capteur absent

- Aucun capteur enregistré avec l'ID spécifié
- `get_sensor()` retourne `None`
- `get_last_measurement()` retourne `None`
- Les routes API retournent `404`

### 2.5 Déconnexion

- Le capteur était en ligne, devient `online: false`
- `consecutive_failures` incrémente
- `last_seen` figre sur l'horodatage de la dernière mesure réussie
- Les routes `availability` montrent le capteur comme indisponible

### 2.6 Reconnexion

- Ancien capteur déconnecté redevient `online: true`
- `consecutive_failures` se réinitialise à 0
- `last_seen` met à jour avec le nouvel horodatage
- Teste le cycle vie capteur : online → disconnected → online

### 2.7 Timeout

- Aucune mesure n'est reçue dans un délai déterminé
- Le moniteur de disponibilité détecte le timeout
- `consecutive_failures` incrémente selon la configuration
- Teste la gestion des pannes réseau

### 2.8 Erreur de transmission

- La mesure est rejetée (erreur de validation, base pleine, etc.)
- `data_validity` peut être `"invalid"` ou `"unavailable"`
- Journalisation de l'erreur dans les logs
- Teste la résilience face aux pannes de matériel logique

### 2.9 Doublons

- Mesures en double (même capteur, même valeur, même fenêtre temporelle)
- Détectées par `is_duplicate()` et ignorées (non insérées en double)
- Teste la déduplication et l'intégrité des données

### 2.10 Plusieurs sources

- Plusieurs capteurs avec des IDs différents
- Mesures simultanées ou alternées
- Vérification que chaque capteur a son propre historique et état
- Teste le support multi-capteurs du système

### 2.11 Variations de mesures

- Ajout de variations aléatoires ou déterminisées aux valeurs mesurées
- Test de la robustesse des filtres et seuils
- Vérification que les variations restent dans les bornes acceptables

## 3. Configuration de la simulation

### 3.1 Via le provider

```python
from MILES_API.app.providers.base import SimulatedProvider

# Création avec configuration
provider = SimulatedProvider(sensors_config={
    "sensor_1": {"location": "lab", "unit": "°C"},
    "sensor_2": {"location": "room_1", "unit": "%"}
})
```

### 3.2 Via l'API

Les routes acceptent les mesures avec `data_origin: "simulated"` lorsqu'elles sont envoyées explicitement.

### 3.2 Via la configuration environnementale

Aucune variable d'environnement n'est requise pour activer/désactiver la simulation ; le contrôle se fait par le code (choix du provider).

## 4. Scénarios de test recommandés

### 4.1 Scénario complet de test

```python
from MILES_API.app.services.sensor_service import SensorService
from MILES_API.app.providers.base import SimulatedProvider
from MILES_API.app.services.database import Database
import tempfile
import os

# Setup avec base temporaire
tmp_db = tempfile.mktemp(suffix=".db")
db = Database(tmp_db)
provider = SimulatedProvider()

service = SensorService(provider, db)

# 1. Enregistrer quelques mesures normales
service.record_measurement("sensor_1", 22.5, "°C", location="lab")
service.record_measurement("sensor_1", 23.1, "°C", location="lab")

# 2. Vérifier l'état
states = service.get_all_sensor_states()
print(f"Capteurs en ligne: {sum(1 for s in states.values() if s.is_online())}")

# 3. Vérifier la dernière mesure
last = service.get_last_measurement("sensor_1")
print(f"Dernière mesure: {last['value']} {last['unit']}")

# 4. Vérifier l'historique
history = service.get_measurements_history("sensor_1", limit=10)
print(f"Historique: {len(history)} mesures")

# 5. Tester le mode stale (données anciennes)
# Simuler une mesure ancienne en modifiant l'horodatage dans la base

# 6. Tester la doublon detection
service.record_measurement("sensor_1", 22.5, "°C", location="lab")  # Doit être ignoré comme doublon

# 7. Arrêt propre
db.close()
```

### 4.2 Scénario de résilience

```python
# Tester le cycle vie capteur : online → disconnected → online
provider = SimulatedProvider()

# Mesures normales
service.record_measurement("sensor_1", 22.5, "°C")

# Déconnexion simulée (pas de nouvelles mesures pendant un moment)
# Vérifier que is_stale() devient vrai après 5 minutes

# Reconnexion
service.record_measurement("sensor_1", 23.0, "°C")  # Doit réinitialiser failures

# Vérifier que le capteur est de nouveau en ligne et les failures sont à 0
```

## 5. Limites de la simulation

- **Pas de matériel physique** : Les mesures simulées ne reflètent pas les caractéristiques réelles des capteurs
- **Plausibilité** : Les valeurs sont génériques et peuvent ne pas correspondre à des capteurs réels
- **Unités** : Unités supportées (`°C`, `hPa`, `m`, `%`, `kg`, `Pa`) mais valeurs par défaut
- **Pas de interférence** : La simulation n'affecte pas le fonctionnement normal si `BaseProvider` est utilisé

## 6. Bonnes pratiques

1. **Toujours identifier la provenance** : Utiliser `data_origin` pour distinguer réel vs simulé
2. **Mode simulation pour les tests uniquement** : Activer `SimulatedProvider` seulement pendant les tests
3. **Nettoyage des données de test** : Supprimer les bases de données temporaires après les tests
4. **Documenter les scénarios** : Noter quel scénario de simulation est utilisé pour chaque test
5. **Ne pas mélanger** : Dans un même système, soit tout est réel, soit tout est simulé (pas de mélange par capteur individuel dans le design actuel)