# Mission M-039 — Service systemd MILES_API

## Objectif

Préparer un service systemd pour le déploiement de MILES_API sur Debian 13.
Ce document est préparatoire et ne active aucun service sur un système réel.

---

## 1. Fichier de service systemd

### 1.1 Contenu du fichier

```ini
[Unit]
Description=MILES_API - API centrale du projet MILES
After=network.target
Wants=network-online.target
Description[fr]=API centrale du projet MILES - Après le réseau cible

[Service]
Type=simple
# Utilisateur non privilégié pour la sécurité
User=miles
# Répertoire de travail (obligatoire pour les chemins relatifs)
WorkingDirectory=/opt/miles-api/Milescorp
# Environnement virtuel Python
Environment="PATH=/opt/miles-api/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin"
# Fichier de configuration avec les variables d'environnement
EnvironmentFile=/opt/miles-api/configs/.env
# Ligne de commande de lancement
ExecStart=/opt/miles-api/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
# Temps d'attente avant déclaration d'échec
ExecStop=/bin/kill -15 $MAINPID
# Redémarrage automatique
Restart=always
RestartSec=10
# Délai d'attente à l'arrêt (secondes)
TimeoutStopSec=30
# Ne pas envoyer SIGKILL, laisser le temps à l'arrêt graceful
SendSIGKILL=no

# Journalisation vers le système de journalisation systemd
StandardOutput=journal
StandardError=journal

# Droits d'utilisateur minimaux
# L'utilisateur 'miles' doit avoir les droits de lecture/écriture sur :
# - /opt/miles-api/data/miles.db
# - /opt/miles-api/logs/miles.log
# - /opt/miles-api/reports/
# - /opt/miles-api/configs/.env

[Install]
# Activé au démarrage du système
WantedBy=multi-user.target
# Alternative pour le démarrage utilisateur
# WantedBy=user.target
```

### 1.2 Création pas à pas

```bash
# 1. Créer l'utilisateur dédié (recommandé pour la sécurité)
sudo useradd -r -s /bin/bash miles

# 2. Copier le fichier de service
sudo cp miles-api.service /etc/systemd/system/miles-api.service

# 3. Récharger la configuration systemd
sudo systemctl daemon-reload

# 4. S'assurer que le répertoire de données existe et a les bonnes permissions
sudo mkdir -p /opt/miles-api/data
sudo chown miles:miles /opt/miles-api/data
sudo chmod 755 /opt/miles-api/data

# 5. S'assurer que le répertoire de logs existe et a les bonnes permissions
sudo mkdir -p /opt/miles-api/logs
sudo chown miles:miles /opt/miles-api/logs
sudo chmod 755 /opt/miles-api/logs

# 6. Activer le service au démarrage
sudo systemctl enable miles-api

# 7. Démarrer le service
sudo systemctl start miles-api

# 8. Vérifier l'état
sudo systemctl status miles-api

# 9. Vérifier que l'API répond
curl -s http://127.0.0.1:8000/api/v1/health
```

### 1.3 Arrêt graceful du service

```bash
# Arrêt propre en envoyant SIGTERM
sudo systemctl stop miles-api

# Vérifier l'arrêt
sudo systemctl status miles-api

# Vérifier les journaux de l'arrêt
sudo journalctl -u miles-api --no-pager -n 20
```

### 1.4 Redémarrage du service

```bash
# Redémarrage classique
sudo systemctl restart miles-api

# Vérifier après redémarrage
curl -s http://127.0.0.1:8000/api/v1/health
```

### 1.5 Journalisation systemd

```bash
# Voir les journaux en temps réel
sudo journalctl -u miles-api -f

# Voir les journaux d'une période donnée
sudo journalctl -u miles-api --since "5 minutes ago"

# Voir les erreurs spécifiques
sudo journalctl -u miles-api --grep "ERROR"

# Taille des journaux
sudo journalctl -u miles-api --disk-usage
```

---

## 2. Débogage du service

### 2.1 Problèmes courants

| Symptôme | Cause probable | Solution |
|----------|----------------|----------|
| Service ne démarre pas | Mauvaise configuration dans .env | Vérifier fichier .env et chemins |
| Service s'arrête immédiatement | Erreur au démarrage uvicorn | Vérifier logs avec `journalctl -u miles-api` |
| API ne répond pas | L'écoute sur 127.0.0.1:8000 bloquée | Vérifier ports firewall, vérifier Processus |
| API répond mais ESP32 inaccessible | Adresse ESP32 erronée | Vérifier ESP32_HOST dans .env |
| Trop de connexions ouvertes | Fuite de connexions HTTP | Vérifier fermeture propert du client uvicorn |

### 2.2 Logs importants à surveiller

```bash
# Erreurs de démarrage
sudo journalctl -u miles-api --grep "ERROR" --since "midnight"

# Arrêts inattendus
sudo journalctl -u miles-api --grep "CRITICAL" --since "24 hours ago"

# Temps de réponse de l'API (extraire des logs applicatifs)
# Les logs uvicorn apparaissent dans journalctl mais aussi dans stdout
```

---

## 3. Permissions minimales

### 2.1 Structure des permissions recommandée

```
drwxr-xr-x  root root   /opt/miles-api/        # Répertoire racine lisible par tous
drwxr-xr-x  miles  miles  /opt/miles-api/data/   # Base de données - écriture par miles
drwxr-xr-x  miles  miles  /opt/miles-api/logs/   # Journaux - écriture par miles
drwxr-xr-x  root  root   /opt/miles-api/configs/ # Configuration - lecture par tous
dr-xr-xr-x  root  root   /opt/miles-api/venv/   # Environnement virtuel - lecture seule
dr-xr-xr-x  root  root   /opt/miles-api/scripts/# Scripts - lecture seule
```

### 2.2 Droits d'écriture nécessaires

L'utilisateur `miles` doit pouvoir écrire sur :
- `/opt/miles-api/data/miles.db` (base de données SQLite)
- `/opt/miles-api/logs/miles.log` (fichier journal)
- `/opt/miles-api/reports/` (création de nouveaux rapports de campagne)

### 2.3 Interdiction

- Ne jamais exécuter le service en tant que `root` (root pour uvicorn est une mauvaise pratique)
- Ne jamais donner les droits `sudo` permanents à l'utilisateur `miles` pour des opérations autres que la gestion de MILES_API

---

## 3. Tests du service

```bash
# Démarrer le service
sudo systemctl start miles-api

# Attendre le démarrage
sleep 3

# Tester l'API
response=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/v1/health)
if [ "$response" = "200" ]; then
    echo "L'API fonctionne correctement"
else
    echo "Problème de connexion à l'API"
    journalctl -u miles-api --no-pager -n 20
fi

# Vérifier l'état du service
systemctl is-active miles-api
systemctl is-enabled miles-api
```

---

## 3. Désinstallation du service

```bash
# Désactiver le service au démarrage
sudo systemctl disable miles-api

# Arrêter le service
sudo systemctl stop miles-api

# Supprimer le fichier de service
sudo rm /etc/systemd/system/miles-api.service

# Récharger la configuration
sudo systemctl daemon-reload

# Supprimer l'utilisateur dédié (optionnel)
sudo userdel -r miles
```

---
*Ce document est préparatoire pour le déploiement futur sur Debian. Il ne modifie aucun système actuel.*