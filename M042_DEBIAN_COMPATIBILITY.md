# Mission M-042 — Compatibilité Debian MILES_API v0.2.0

## État des lieux

Le système Debian actuel fonctionne temporairement depuis une clé USB, en attendant l'installation sur SSD. Aucune installation physique ni modification de l'ISO Debian n'a été effectuée dans le cadre de cette mission.

## 1. Compatibilité des imports Python

Les imports suivants sont sensibles à la casse et doivent être cohérents :

```python
from MILES_API.app.models.sensor import Sensor  # Correct (préfixe MILES_API.)
from app.models.sensor import Sensor             # Peut échouer selon sys.path
from models.sensor import Sensor                  # Déconseillé
```

**Recommandation** : Toujours utiliser `from MILES_API.app...` ou ajouter le répertoire au `PYTHONPATH`.

## 2. Chemins de fichiers

Les chemins utilisés dans le code sont principalement indépendants de la plateforme grâce à `os.path` et aux chemins bruts Python (raw strings) :

```python
db_path = r"./data/miles.db"  # Chemin relatif (fonctionne sur Windows/Debian)
db_path = os.path.join(".", "data", "miles.db")  # Chemin interopérable
```

**Attention** : Les chemins codés en dur (comme `./data/miles.db`) doivent être vérifiés sur Linux où les séparateurs de chemin sont des `/` (déjà le cas dans les chemins actuels).

## 3. Dépendances Python

Les dépendances déjà présentes dans l'environnement v0.1.1 et compatibles v0.2.0 :

- `fastapi` : Version existante, compatible avec les nouvelles routes
- `pydantic` : Version existante, les modèles v0.2.0 utilisent les fonctionnalités existantes
- `sqlite3` : Disponible nativement sous Debian 12/13
- `httpx` : Pour le client ESP32 (existant)
- `python-dotenv` : Pour la configuration (existant)

**Aucune nouvelle dépendance** n'a été ajoutée pour v0.2.0 au-delà de ce qui existait déjà dans v0.1.1.

## 3. Configuration SQLite

La base de données SQLite est stockée dans `./data/miles.db` (chemin relatif). Sous Debian :

- Le fichier peut être placé dans `/opt/miles-api/data/miles.db` ou dans le répertoire de l'utilisateur
- Les permissions utilisateur doivent permettre l'écriture dans le répertoire de la base
- SQLite nécessite aucun paquet supplémentaire (disponible dans le standard Debian)

## 4. Permissions Linux

### 4.1 Utilisateur classique

L'API MILES_API peut tourner en utilisateur classique avec les permissions suivantes :

- Lecture/écriture sur `./data/miles.db`
- Lecture/écriture sur `./logs/miles.log`
- Lecture sur `./config/.env` (si présent)

### 4.2 Démarrage en tant que service systemd

Non testé dans le cadre de M-042 (pas d'installation Debian physique). Cependant, le fichier `miles.py` au root du projet suggère une intention de déploiement système.

**Fichier systemd non créé** dans M-042 (aucune service unit n'a été ajouté).

## 5. Arrêt propre et signaux Linux

L'architecture actuelle utilise `asyncio.create_task()` pour la surveillance ESP32 et `lifespan` pour la gestion du cycle de vie FastAPI. Sous Debian :

- `CTRL+C` sur le processus Python envoie `SIGINT`
- FastAPI/lifespan gère l'arrêt propre via `yield`
- `db.close()` est appelé à l'arrêt
- `esp32_monitor.stop()` et `esp32_client.close()` sont appelés

## 5. Sauvegarde et migration sous Debian

### 5.1 Procédure de sauvegarde

```bash
# Sauvegarde de la base de données SQLite
cp /chemin/vers/miles.db /chemin/sauvegarde/miles_$(date +%Y%m%d).db

# Vérification d'intégrité
sqlite3 /chemin/sauvegarde/miles_$(date +%Y%m%d).db "PRAGMA integrity_check"
```

### 5.2 Migration vers v0.2.0

```bash
# Sur un système Debian avec Python et les dépendances MILES_API installés :
python /chemin/vers/MILES_API/migrate_0.2.0.py

# Vérifier PRAGMA user_version = 2
sqlite3 miles.db "PRAGMA user_version"
```

### 5.3 Rollback vers v0.1.1

```bash
# Restaurer la sauvegarde
cp /chemin/sauvegarde/miles_20261208.db /opt/miles-api/data/miles.db

# Mettre à jour la version
sqlite3 miles.db "PRAGMA user_version = 1"
```

## 6. Service systemd (non créé dans M-042)

Aucun fichier de service systemd n'a été créé dans le cadre de M-042. La création potentielle inclurait :

- Un fichier `/etc/systemd/system/miles-api.service`
- Des options pour démarrer/d'arrêter proprement
- Des signaux de gestion SIGTERM/SIGINT
- Des journaux orientés systemd

**Note** : Non inclus dans la portée M-042 (voir restriction "Ne pas installer de système").

## 7. Adaptation de la configuration v0.2.0

Le fichier `MILES_API/app/config.py` contient déjà les configurations nécessaires :

```python
MILES_API_HOST: str = "127.0.0.1"
MILES_API_PORT: int = 8000
MILES_API_VERSION: str = "0.1.1"  # Sera mis à jour lors du déploiement
MILES_ENV: str = "development"
```

**Pour Debian** : Il serait nécessaire de :

- S'assurer que le fichier `.env` existe avec les bonnes variables
- Adapter `MILES_API_PORT` si besoin (port 80 pour un déploiement classique, 8000 pour le développement)
- Adapter `MILES_DATABASE_PATH` si la base n'est plus dans `./data/miles.db`
- Activer explicitement la simulation si nécessaire : `MILES_SIMULATION="false"` (par défaut réel)

## 8. Points d'attention Debian

- **Clé USB temporaire** : Le système actuel fonctionne sur clé USB, attention à l'usure et à la persistance des données
- **Pas d'ISO modifiée** : Aucune modification de l'image Debian n'a été effectuée
- **Dépendances** : Toutes les dépendances Python sont déjà disponibles dans l'environnement v0.1.1
- **SQLite en lecture seule** : En cas de pleine disque, SQLite peut passer en mode lecture seule