# CHANGELOG — MILES_API

## [0.1.0] — 2026-12-07

### Ajouté
- Architecture complète de l'API MILES (FastAPI, uvicorn, httpx, pydantic)
- Routes : `/`, `/api/v1/health`, `/api/v1/system/status`
- Routes ESP32 : `/api/v1/esp32/health`, `/api/v1/esp32/status`, `/api/v1/esp32/ping`, `/api/v1/esp32/echo`, `/api/v1/esp32/telemetry`
- Route `/api/v1/logs` pour consulter les événements récents
- Client HTTP asynchrone pour l'ESP32 (httpx, avec gestion des erreurs)
- Moniteur de disponibilité ESP32 (détection online/offline, reconnexions)
- Base de données SQLite pour les événements système et les changements d'état
- Journalisation structurée
- Tests unitaires avec pytest (sans ESP32 physique)
- Script de test d'intégration matériel (scripts/test_integration.py)
- Fichier de service systemd pour déploiement Debian 13
- Documentation complète (README, INSTALLATION via deployment/README.md)

### Notes
- L'API écoute sur localhost (127.0.0.1) par défaut
- Aucun secret n'est stocké dans le dépôt (.env ignoré par Git)
- Le firmware ESP32 (MILES_WIFI_TEST v1.2.1) n'est pas modifié
- L'IA n'est pas encore intégrée (ia_available: false)
