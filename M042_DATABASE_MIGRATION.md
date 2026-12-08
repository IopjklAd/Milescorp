# Mission M-042 — Migration de la base de données MILES_API v0.1.1 → v0.2.0

## Objectif

Documenter la procédure de migration de la base de données SQLite de MILES_API de la version v0.1.1 à v0.2.0, en conservant toutes les données existantes.

## 1. État actuel de la base de données v0.1.1

La base de données `miles.db` en version v0.1.1 contient les tables suivantes :

| Table | Description | Lignes |
|-------|-------------|--------|
| `system_events` | Événements système (démarrage, arrêt, erreurs) | 606 (dans l'environnement de test) |
| `esp32_state_changes` | Changements d'état de l'ESP32 | 0 (dans l'environnement de test) |
| `communication_errors` | Erreurs de communication API | 0 (dans l'environnement de test) |

**Version** : `PRAGMA user_version = 0`

## 2. Nouvelles tables v0.2.0

La migration v0.2.0 ajoute trois tables sans modifier les existantes :

### 2.1 Table `sensor_readings`

```sql
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    sensor_id TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    metadata_json TEXT,
    data_origin TEXT NOT NULL DEFAULT 'real',
    data_validity TEXT NOT NULL DEFAULT 'valid',
    FOREIGN KEY (sensor_id) REFERENCES sensor_config(sensor_id)
)
```

**Utilisation** : Historique des mesures capteurs.
**Index** : `idx_sensor_readings_sensor_id`, `idx_sensor_readings_timestamp`, `idx_sensor_readings_origin`, `idx_sensor_readings_validity`

### 2.2 Table `sensor_config`

```sql
CREATE TABLE IF NOT EXISTS sensor_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor_id TEXT UNIQUE NOT NULL,
    location TEXT,
    unit TEXT NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    schema_version TEXT DEFAULT 'v1.1',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
)
```

**Utilisation** : Configuration des capteurs (emplacement, unité, statut actif).

### 2.3 Table `sensor_health`

```sql
CREATE TABLE IF NOT EXISTS sensor_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor_id TEXT UNIQUE NOT NULL,
    online BOOLEAN DEFAULT 1,
    last_seen TEXT NOT NULL,
    rssi INTEGER,
    consecutive_failures INTEGER DEFAULT 0,
    data_origin TEXT NOT NULL DEFAULT 'real',
    data_validity TEXT NOT NULL DEFAULT 'valid',
    updated_at TEXT DEFAULT (datetime('now'))
)
```

**Utilisation** : État de santé actuel de chaque capteur (en ligne, dernière visibilité, échecs consécutifs, RSSI).

## 3. Migration pas à pas

### 3.1 Préparation

1. **Sauvegarde** : Effectuer une copie de la base de données existante
   ```bash
   cp miles.db miles_backup_v0.1.1.db
   ```

2. **Vérification de l'intégrité**
   ```bash
   sqlite3 miles.db "PRAGMA integrity_check"
   # Doit retourner : ok
   ```

3. **Vérification de la version actuelle**
   ```bash
   sqlite3 miles.db "PRAGMA user_version"
   # Doit retourner : 0
   ```

### 3.2 Exécution de la migration

**Méthode recommandée** : Exécuter le script Python fourni

```bash
python MILES_API/migrate_0.2.0.py
```

**Résultats attendus** :
```
Version actuelle de la base: 0
Table 'sensor_readings' créée avec succès.
Index sur sensor_readings créés avec succès.
Table 'sensor_config' créée avec succès.
Table 'sensor_health' créée avec succès.
Vérification d'intégrité: ok
Migration v0.2.0 terminée avec succès!
```

**Résultat** : `PRAGMA user_version` passe à `2`.

### 3.3 Post-migration

1. **Nouvelle vérification d'intégrité**
   ```bash
   sqlite3 miles.db "PRAGMA integrity_check"
   # Doit retourner : ok
   ```

2. **Vérification des nouvelles tables**
   ```bash
   sqlite3 miles.db "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
   # Doit afficher : communication_errors, esp32_state_changes, sensor_config, sensor_health, sensor_readings, sqlite_sequence, system_events
   ```

3. **Validation des données existantes**
   ```bash
   sqlite3 miles.db "SELECT COUNT(*) FROM system_events"
   # Doit retourner : 606 (ou le nombre initial de lignes)
   ```

## 4. Rollback vers v0.1.1

En cas de problème avec la migration v0.2.0 :

### 4.1 Restauration de la sauvegarde

```bash
cp miles_backup_v0.1.1.db miles.db
```

### 4.2 Mise à jour de la version

```bash
sqlite3 miles.db "PRAGMA user_version = 1"
```

### 4.3 Vérification

```bash
sqlite3 miles.db "PRAGMA user_version"
# Doit retourner : 1
```

## 5. Cas d'utilisation courants

### 5.1 Nouveau déploiement

Pour une installation propre de MILES_API v0.2.0 :

```bash
# La migration s'exécute automatiquement au premier lancement
# via le lifespan de l'application FastAPI (voir app/main.py)
```

### 5.2 Mise à jour depuis v0.1.1

Pour mettre à jour une installation existante :

```bash
# 1. Sauvegarde
cp miles.db miles_backup_v0.2.0.db

# 2. Exécution de la migration
python MILES_API/migrate_0.2.0.py

# 3. Validation
sqlite3 miles.db "PRAGMA integrity_check"
sqlite3 miles.db "PRAGMA user_version"
# Doit retourner : 2
```

## 6. Limitations

- La migration est **idempotente** : elle peut être exécutée plusieurs fois sans effet secondaire (les tables sont créées avec `IF NOT EXISTS`)
- Aucune donnée existante n'est modifiée ou supprimée
- Seules de nouvelles tables sont ajoutées ; les tables v0.1.1 restent intactes et consultables
- Les anciens schémas (system_events, esp32_state_changes, communication_errors) sont en lecture seule par rapport aux nouvelles fonctionnalités capteurs

## 7. Liens vers les scripts

- Script de migration principal : `MILES_API/migrate_0.2.0.py`
- Documentation associée : `M042_IMPLEMENTATION_REPORT.md`, `M042_TEST_REPORT.md`