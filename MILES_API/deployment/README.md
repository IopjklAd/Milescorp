# Déploiement de MILES_API sur Debian 13

Ce document explique comment déployer MILES_API sur le PC MILES exécutant
Debian 13.

## Prérequis

- Python 3.10+
- pip et venv
- Un utilisateur système `miles` dédié

## Installation

### 1. Créer l'utilisateur de service

```bash
sudo useradd -r -s /bin/false -d /opt/miles miles
sudo mkdir -p /opt/miles
sudo chown miles:miles /opt/miles
```

### 2. Cloner le dépôt

```bash
cd /opt/miles
sudo -u miles git clone https://github.com/Miles-corp/Milescorp.git
cd Milescorp/MILES_API
```

### 3. Créer l'environnement virtuel et installer les dépendances

```bash
sudo -u miles python3 -m venv .venv
sudo -u miles .venv/bin/pip install -r requirements.txt
```

### 4. Configurer le fichier d'environnement

```bash
sudo -u miles cp .env.example .env
sudo -u miles nano .env
```

Adaptez les valeurs selon votre configuration (notamment `MILES_REMOTE_BASE_URL` et `ESP32_HOST`).

### 5. Créer le service systemd

Copiez le fichier `miles-api.service` dans `/etc/systemd/system/` :

```bash
sudo cp deployment/miles-api.service /etc/systemd/system/miles-api.service
sudo systemctl daemon-reload
sudo systemctl enable miles-api
sudo systemctl start miles-api
```

### 6. Vérifier le fonctionnement

```bash
sudo systemctl status miles-api
curl http://127.0.0.1:8000/api/v1/health
curl http://127.0.0.1:8000/api/v1/esp32/health
```

### 7. Diagnostic

```bash
# Journaux du service
sudo journalctl -u miles-api -f

# Vérifier que le port 8000 est écouté
ss -tlnp | grep 8000
```

## Désinstallation

```bash
sudo systemctl stop miles-api
sudo systemctl disable miles-api
sudo rm /etc/systemd/system/miles-api.service
sudo systemctl daemon-reload
sudo rm -rf /opt/miles/Milescorp
```

## Notes importantes

- L'API écoute par défaut sur `127.0.0.1` (localhost uniquement).
- Pour exposer l'API sur le réseau local, modifiez `MILES_API_HOST` dans `.env`.
- La base de données SQLite est stockée dans `data/miles.db`.
- Les journaux sont stockés dans `logs/miles.log`.
- Aucune clé secrète n'est stockée dans le dépôt Git.
