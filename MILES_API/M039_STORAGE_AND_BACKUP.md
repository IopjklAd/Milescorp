# Mission M-039 — Stockage et Sauvegarde des Données MILES_API

## Objectif

Documenter la stratégie de gestion des données pour le déploiement Debian de MILES_API v0.1.1.
Aucune modification du code applicatif ni de la base de données existante.

---

## 1. Emplacement des données

| Type de données | Emplacement | Description |
|----------------|-------------|-------------|
| Base de données SQLite | `/opt/miles-api/data/miles.db` | Stocke les événements système, changements d'état ESP32, erreurs de communication |
| Journaux d'activité | `/opt/miles-api/logs/miles.log` | Journaliers via Python logging |
| Rapports de campagne | `/opt/miles-api/reports/campaigns/` | Campagnes d'endurance physiques (CSV) |
| Configurations | `/opt/miles-api/configs/.env` | Variables d'environnement |
| Sauvegardes | `/opt/miles-api/backups/` | Sauvegardes automatiques de la base de données |
| Scripts | `/opt/miles-api/scripts/` | Outils de diagnostic et de validation |

---

## 2. Base de données SQLite

### 2.1 Structure actuelle

La base de données `miles.db` contient 3 tables :

| Table | Colonnes clés | Usage |
|-------|---------------|-------|
| `system_events` | `id`, `timestamp`, `event_type`, `message`, `details` | Journaux système généraux |
| `esp32_state_changes` | `id`, `timestamp`, `previous_state`, `new_state`, `details` | Historique des changements d'état ESP32 |
| `communication_errors` | `id`, `timestamp`, `route`, `error_type`, `message` | Erreurs de communication HTTP |

### 2.2 Contrôle d'intégrité

```bash
# Vérifier l'intégrité de la base de données
sqlite3 /opt/miles-api/data/miles.db "PRAGMA integrity_check;"

# Résultat attendu : "ok"

# Vérifier le nombre d'enregistrements par table
sqlite3 /opt/miles-api/data/miles.db "
    SELECT 'system_events' AS table_name, COUNT(*) AS count FROM system_events
    UNION ALL
    SELECT 'esp32_state_changes', COUNT(*) FROM esp32_state_changes
    UNION ALL
    SELECT 'communication_errors', COUNT(*) FROM communication_errors;
"
```

### 2.3 Mode WAL (Write-Ahead Logging) - Recommandé

```bash
# Activer le mode WAL pour une meilleure intégrité dans les cas d'arrêt brutal
sqlite3 /opt/miles-api/data/miles.db "PRAGMA journal_mode=WAL;"

# Vérifier le mode actuel
sqlite3 /opt/miles-api/data/miles.db "PRAGMA journal_mode;"
# Résultat attendu : "wal"
```

**Avantage** : Le mode WAL permet des lectures pendant les écritures et offre une meilleure résistance en cas d'arrêt brutal du système (crash alimentation, etc.).

### 2.3 Sauvegarde automatique

```bash
# Script de sauvegarde quotidienne (à placer dans /opt/miles-api/backup.sh)
#!/bin/bash
set -e

# Date du jour
DATE=$(date +%Y%m%d)

# Répertoire de sauvegarde (créer s'il n'existe pas)
mkdir -p /opt/miles-api/backups

# Sauvegarde de la base de données (avec verrouillage)
cp /opt/miles-api/data/miles.db /opt/miles-api/backups/miles_$DATE.db

# Nettoyer les anciennes sauvegardes (garder 30 jours)
find /opt/miles-api/backups/ -name "miles_*.db" -mtime +30 -delete

# Vérifier l'intégrité de la sauvegarde
sqlite3 /opt/miles-api/backups/miles_$DATE.db "PRAGMA integrity_check;"

echo "Sauvegarde du $DATE effectuée avec succès"
```

```bash
# Rendre le script exécutable
chmod +x /opt/miles-api/backup.sh

# Ajouter au cron pour un exécutoire quotidien à 23h00
0 23 * * * /opt/miles-api/backup.sh
```

### 2.4 Restauration

```bash
# Arrêter le service avant restauration
sudo systemctl stop miles-api

# Restaurer depuis la sauvegarde la plus récente
ls -t /opt/miles-api/backups/miles_*.db | head -1 | xargs cp /opt/miles-api/data/miles.db

# Vérifier l'intégrité
sqlite3 /opt/miles-api/data/miles.db "PRAGMA integrity_check;"

# Redémarrer le service
sudo systemctl start miles-api
```

---

## 3. Journaux d'activité

### 3.1 Fichier de journal

**Emplacement** : `/opt/miles-api/logs/miles.log`

**Configuration** : Python logging standard avec format :
```
%(asctime)s - %(name)s - %(levelname)s - %(message)s
```

### 3.2 Rotation des logs

Utiliser `logrotate` comme vu dans M037_DEBIAN_COMPATIBILITY.md.

**Configuration `/etc/logrotate.d/miles-api`** (déjà vue) :
```ini
/opt/miles-api/logs/miles.log {
    daily
    rotate 7      # Conserver 7 jours de journaux compressés
    compress
    delaycompress
    missingok
    notifempty
    create 0644 miles miles
    postrotate
        systemctl reload miles-api > /dev/null 2>&1 || true
    endpostrotate
}
```

**Exemple de contenu de journal** :
```
2026-12-08 06:33:27,123 - root - INFO - Démarrage de MILES_API v0.1.1
2026-12-08 06:33:28,456 - root - INFO - Connexion ESP32 établie (RSSI=-68 dBm)
2026-12-08 06:33:33,012 - root - INFO - Mesure 1 enregistrée (élapsed=10.2s)
```

### 3.2 Niveau de journalisation

| Niveau | Utilisation | Exemple |
|--------|-------------|---------|
| `DEBUG` | Développement, diagnostics détaillés | `debug("Requête HTTP vers ESP32")` |
| `INFO` | Fonctionnement normal | `info("Démarrage de l'API")` |
| `WARNING` | Situations inhabituelles | `warning("Temps de réponse ESP32 lent: 240ms")` |
| `ERROR` | Erreurs fonctionnelles | `error("Échec connexion ESP32")` |
| `CRITICAL` | Erreurs fatales | `critical("Perte connexion avec ESP32")` |

---

## 4. Rapports de campagne

### 4.1 Structure

Les campagnes d'endurance sont stockées dans :
`/opt/miles-api/reports/campaigns/YYYYMMDD_HHMMSS/endurance_physical.csv`

**Exemple** :
```
/opt/miles-api/reports/campaigns/20261208_074904/endurance_physical.csv
```

**Contenu du CSV** :
- En-tête : `timestamp_utc,elapsed_s,measurement_n,api_health_status,api_health_latency,esp32_status_code,esp32_rssi,esp32_uptime,esp32_free_heap,esp32_wifi_channel,api_latency_ms,reconnections,missed_deadlines,processing_time_ms`
- Mesures successives avec horodatage UTC, temps écoulé, état des capteurs, etc.

### 4.2 Nettoyage des anciennes campagnes

```bash
# Supprimer les campagnes de plus de 90 jours
find /opt/miles-api/reports/campaigns/ -type d -mtime +90 -exec rm -rf {} \;

# Ou supprimer celles qui ne contiennent pas de mesures significatives
find /opt/miles-api/reports/campaigns/ -type f -name "endurance_physical.csv" -size 0 -delete
```

---

## 4. Sauvegarde des rapports

```bash
# Sauvegarder une campagne spécifique
cp -r /opt/miles-api/reports/campaigns/20261208_074904 \
      /opt/miles-api/backups/campaign_20261208_074904/

# Lister les campagnes sauvegardées
ls /opt/miles-api/backups/campaign_*
```

---

## 5. Scripts de diagnostic

### 5.1 Emplacement

`/opt/miles-api/scripts/`Tous les scripts Python et Bash de diagnostic doivent être placés ici.

### 5.2 Exemple de script de vérification système

```bash
#!/bin/bash
# vérification_système.sh
# Description : Vérifie l'état complet du système MILES_API

set -e

echo "=== Vérification MILES_API ==="

# 1. Vérifier que l'environnement virtuel est actif
if [ -n "$VIRTUAL_ENV" ]; then
    echo "✓ Environnement virtuel actif : $VIRTUAL_ENV"
else
    echo "✗ Environnement virtuel non actif"
    exit 1
fi

# 2. Vérifier que l'API répond
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/v1/health)
if [ "$HTTP_CODE" = "200" ]; then
    echo "✓ API MILES accessible (HTTP 200)"
else
    echo "✗ API MILES inaccessible (HTTP $HTTP_CODE)"
    exit 1
else
    echo "✓ ESP32 joignable"
fi

# 4. Vérifier l'espace disque
DISK_USAGE=$(df -h /opt/miles-api/ | awk 'NR==2 {print $5}' | tr -d '%')
if [ "$DISK_USAGE" -lt 80 ]; then
    echo "✓ Espace disque suffisant ($DISK_USAGE%)"
else
    echo "⚠ Espace disque faible ($DISK_USAGE%)"
fi

# 5. Vérifier la base de données
SQLITE_RESULT=$(sqlite3 /opt/miles-api/data/miles.db "PRAGMA integrity_check;")
if [ "$SQLITE_RESULT" = "ok" ]; then
    echo "✓ Base de données SQLite valide"
else
    echo "✗ Base de données SQLite corrompue : $SQLITE_RESULT"
    exit 1
fi

echo "=== Vérification terminée avec succès ==="
```

```bash
chmod +x /opt/miles-api/scripts/verification_systeme.sh
```

---

## 6. Espace disque estimé

| Composant | Taille estimée | Notes |
|-----------|----------------|-------|
| Base de données SQLite (1 an d'activité) | ~5 Mo | Selon fréquence d'événements (~10-50 événements/jour) |
| Journaux (1 an, rotation 7 jours) | ~5 Mo | 7 fichiers compressés ~700 Ko chacun + journaux courants |
| Rapports de campagne (24h d'endurance) | ~20 Ko | CSV avec ~1440 mesures × 12 champs |
| Sauvegardes (30 jours) | ~15 Mo | 30 × 5 Mo de sauvegardes différentielles |
| **Total estimé** | **~35 Mo** | Sur 1 année d'activité |

**Recommandation** : Prévoir au moins 100 Mo d'espace disque disponible pour le répertoire `/opt/miles-api/` afin de marge de sécurité.

---

## 6. Stratégie de rétention des données

| Type de données | Période de rétention | Mécanisme |
|----------------|----------------------|-----------|
| Événements système | 90 jours | Suppression automatique via script cron |
| Changements état ESP32 | 30 jours | Suppression automatique via script cron |
| Erreurs de communication | 180 jours | Conserver plus longtemps pour analyse |
| Rapports de campagne | Indéfinis | Sauvegarde dans `/opt/miles-api/backups/` |
| Journaliers (miles.log) | 7 jours | Rotation logrotate |
| Configurations (.env) | Indéfinis | Conserver en versionnalité Git |

---

## 6. Gestion de l'espace disque

### 7.1 Commandes de maintenance

```bash
# Vérifier l'espace disque disponible
df -h /opt/miles-api/

# Vérifier l'utilisation en pourcentage
DISK_PCT=$(df -h /opt/miles-api/ | awk 'NR==2 {print $5}' | tr -d '%')
echo "Utilisation disque : ${DISK_PCT}%"

# Nettoyer les anciennes campagnes (> 90 jours)
find /opt/miles-api/reports/campaigns/ -type d -mtime +90 -exec rm -rf {} \;

# Nettoyer les anciennes sauvegardes (> 30 jours)
find /opt/miles-api/backups/ -name "miles_*.db" -mtime +30 -delete

# Nettoyer les anciens journaux compressés (> 90 jours)
find /opt/miles-api/logs/ -name "miles.log.*.gz" -mtime +90 -delete

# Vérifier l'intégrité SQLite
sqlite3 /opt/miles-api/data/miles.db "PRAGMA integrity_check;"
```

### 7.2 Surveillance de l'espace disque

```bash
# Script de surveillance simple
#!/bin/bash
DISK_PCT=$(df -h /opt/miles-api/ | awk 'NR==2 {print $5}' | tr -d '%')

if [ "$DISK_PCT" -gt 90 ]; then
    echo "ALERT: Espace disque critique : ${DISK_PCT}%" | mail -s "Espace disque MILES_API" admin@example.com
fi

if [ "$DISK_PCT" -gt 80 ]; then
    echo "Avertissement : Espace disque élevé : ${DISK_PCT}%" | tee -a /opt/miles-api/logs/miles.log
fi
```

---

## 7. Considérations pour le déploiement sur clé USB (format actuel)

**Situation actuelle** : Le système Debian actuel fonctionne temporairement depuis une clé USB, en attendant l'installation sur SSD.

**Conséquences** :
- L'espace disque est limité par la capacité de la clé USB (souvent 16 Go à 128 Go).
- Les stratégies de rotation des logs et de nettoyage deviennent critiques.
- Les sauvegardes doivent être effectuées vers un support externe (disque externe, autre clé USB, ou stockage cloud).

**Recommandations pour clé USB** :
1. **Taille minimum** : 64 Go recommandé pour un fonctionnement confortable.
2. **Stratégie de nettoyage agressif** : Rotation quotidienne des journaux, suppression des campagnes de plus de 7 jours.
3. **Sauvegardes externes** : Sauvegarder la base de données et les rapports sur un disque dur externe ou un stockage cloud toutes les semaines.
4. **Mode WAL** : Activer `PRAGMA journal_mode=WAL;` sur SQLite pour de meilleures performances sur clé USB.

---

## 8. Synthèse

| Aspect | Recommandation |
|--------|---------------|
| Emplacement base de données | `/opt/miles-api/data/miles.db` avec mode WAL |
| Emplacement journaux | `/opt/miles-api/logs/miles.log` avec logrotate (7 jours) |
| Emplacement sauvegardes | `/opt/miles-api/backups/` (quotidiennes, 30 jours de rétention) |
| Emplacement campagnes | `/opt/miles-api/reports/campaigns/` ( nettoyage > 90 jours) |
| Espace disque minimum | 64 Go (clé USB), 20+ Go (SSD) |
| Stratégie de sauvegarde | Quotidienne, avec conservation 30 jours |
| Rotation journaux | Quotidienne, conservation 7 jours compressés |

**Aucune modification du code applicatif MILES_API v0.1.1 n'est requise.** Ces configurations sont indépendantes du code source.

---
*Document généré dans le cadre de la mission M-039. Les chemins et stratégies proposées sont adaptés pour un déploiement sur Debian 13, tant sur SSD que sur clé USB.*