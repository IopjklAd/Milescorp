# Mission M-039 — Design de la base de données SQLite

## Objectif

Proposer le design des tables nécessaires pour MILES_API v0.1.1, estimer le volume de stockage selon plusieurs fréquences d'acquisition, avec hypothèses explicites.
Aucune modification de la base de données existante (`data/miles.db`).

---

## 1. Tables nécessaires

### 1.1 Table `system_events`

| Colonne | Type | Contraintes | Description |
|---------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Identifiant unique |
| `timestamp` | TEXT | NOT NULL, format ISO 8601 UTC | Horodatage de l'événement |
| `event_type` | TEXT | NOT NULL | Type d'événement (`startup`, `shutdown`, `state_change`, `error`) |
| `message` | TEXT | NOT NULL | Message descriptif |
| `details` | TEXT | NULL autorisé | Détails supplémentaires (optionnel) |

**Index** : Aucun index supplémentaire (la table est principalement lue séquentiellement). L'index implicite sur `id` et sur `timestamp` via la PRIMARY KEY.

---

### 1.2 Table `esp32_state_changes`

| Colonne | Type | Contraintes | Description |
|---------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Identifiant unique |
| `timestamp` | TEXT | NOT NULL, format ISO 8601 UTC | Horodatage du changement |
| `previous_state` | TEXT | NOT NULL | État précédent (`online`, `offline`, `unknown`) |
| `new_state` | TEXT | NOT NULL | Nouvel état (`online`, `offline`, `unknown`) |
| `details` | TEXT | NULL autorisé | Informations complémentaires (RSSI, firmware, etc.) |

**Objectif** : Suivre l'historique des transitions d'état de l'ESP32.

---

### 1.3 Table `communication_errors`

| Colonne | Type | Contraintes | Description |
|---------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Identifiant unique |
| `timestamp` | TEXT | NOT NULL, format ISO 8601 UTC | Horodatage de l'erreur |
| `route` | TEXT | NOT NULL | Point de terminaison concerné (`/api/v1/health`, `/api/v1/esp32/status`, etc.) |
| `error_type` | TEXT | NOT NULL | Catégorie d'erreur (`TimeoutError`, `ConnectError`, `HTTPError`, `Exception`) |
| `message` | TEXT | NOT NULL | Message d'erreur détaillé |

**Objectif** : Journalner les erreurs de communication significatives pour le débogage.

---

## 2. Estimation du volume de stockage

### 2.1 Taille par enregistrement

| Table | Champs | Taille estimée par enregistrement |
|---------|--------|-----------------------------------|
| `system_events` | 5 champs | ~100 octets (horodatage ~32 chars + event_type ~20 chars + message ~40 chars + details ~32 chars + id) |
| `esp32_state_changes` | 5 champs | ~120 octets (inclut les états WiFi, firmware) |
| `communication_errors` | 5 champs | ~130 octets (inclut route et type d'erreur) |

**Moyenne par enregistrement** : ~115 octets.

---

### 2.2 Estimation sur 1 année d'activité

| Scénario | Fréquence | Enregistrements/an | Taille estimée | Commentaires |
|----------|-----------|-------------------|----------------|--------------|
| **Scénario léger** | 1 événement/système/jour | ~365 | ~35 Ko | Démarrage/arrêt seulement, pas de sondes ESP32 dans ce scénario |
| **Scénario moyen** | 1 sonde ESP32 toutes les 5 min | 105 120 | ~12 Mo | Correspond approximativement au scenario d'endurance 24h étendu |
| **Scénario lourd** | 1 sonde ESP32 toutes les 30 secondes | 288 000 | ~32 Mo | Scenario de surveillance intensive continue |

**Note** : Les tailles n'incluent pas les éventuels `details` champ long contenant des traces complètes ou des données JSON étendues.

---

### 2.2 Schéma de rétention

| Type de données | Période de rétention | Action |
|----------------|----------------------|----------|
| `system_events` | 90 jours | Suppression automatique par script cron (voir M039_STORAGE_AND_BACKUP.md) |
| `esp32_state_changes` | 30 jours | Suppression automatique |
| `communication_errors` | 180 jours | Conservation prolongée pour analyse de tendances |

### 2.3 Politique de nettoyage

```sql
-- Supprimer les événements de plus de 90 jours
DELETE FROM system_events 
WHERE timestamp < datetime('now', '-90 days');

-- Supprimer les changements d'état de plus de 30 jours
DELETE FROM esp32_state_changes 
WHERE timestamp < datetime('now', '-30 days');

-- Supprimer les erreurs de plus de 180 jours
DELETE FROM communication_errors 
WHERE timestamp < datetime('now', '-180 days');
```

### 2.4 Gestion des doublons

Aucun mécanisme de dédup automatique n'est implémenté dans le code actuel.
**Recommandation** : Si nécessaire, ajouter une contrainte unique partielle sur `(timestamp, event_type)` pour `system_events`, mais cela peut bloquer les événements consécutifs à la même seconde. Mieux vaut laisser le code actuel (INSERT sans contrainte de doublon) et effectuer un nettoyage périodique à la place.

---

## 3. Schéma complet (SQL de création)

```sql
CREATE TABLE IF NOT EXISTS system_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    message TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS esp32_state_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    previous_state TEXT NOT NULL,
    new_state TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS communication_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    route TEXT NOT NULL,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL
);
```

---

## 3. Index recommandés (optionnels)

Bien que le code actuel fonctionne sans index supplémentaires, ceux-ci peuvent améliorer les performances de requête pour les rapports :

```sql
-- Index sur l'horodatage pour les requêtes de tri et de filtre
CREATE INDEX idx_system_events_timestamp ON system_events(timestamp DESC);
CREATE INDEX idx_esp32_state_changes_timestamp ON esp32_state_changes(timestamp DESC);
CREATE INDEX idx_communication_errors_timestamp ON communication_errors(timestamp DESC);
```

**Note** : Ces index sont optionnels et n'ont pas été ajoutés dans le code actuel de MILES_API. Ils peuvent être ajoutés ultérieurement si les performances de requête deviennent un problème.

---

## 4. Migration depuis l'existant

La base de données existante `data/miles.db` contient déjà ces 3 tables (créées au premier lancement du script `database.py`). Aucune modification n'est nécessaire.

**Vérification** :
```bash
sqlite3 /opt/miles-api/data/miles.db ".tables"
# Doit afficher : system_events esp32_state_changes communication_errors
```

---

## 5. Export et.import

**Export vers CSV** :
```bash
sqlite3 -header -csv /opt/miles-api/data/miles.db "SELECT * FROM system_events;" > /opt/miles-api/reports/system_events_20261208.csv
```

**Import depuis CSV** (attention aux types de données) :
```bash
sqlite3 /opt/miles-api/data/miles.db ".import system_events_20261208.csv system_events"
# Vérifier : les colonnes de type TEXT sont préservées, les INTEGER deviennent automatiquement des nombres
```

---

## 6. Synthèse

| Aspect | Recommandation |
|--------|---------------|
| Tables | 3 tables identiques à l'existant |
| Stockage estimé | 35 Mo sur 1 an (scénario moyen) |
| Rétention | 90/30/180 jours selon type de données |
| Index | Optionnels (à ajouter si besoin) |
| Migration | Aucune nécessaire (schéma existant) |
| Nettoyage | Scripts SQL fournis |

**Aucune modification du code applicatif MILES_API v0.1.1 n'est requise.** Le schema existant est conservé tel quel.

---
*Document généré dans le cadre de la mission M-039.*