# CHANGELOG — MILES_API

## En développement · v0.2.0 · 2026-12-13

- [M046](M046_CONNECTOR.md) ajoute le fournisseur ESP32, la validation stricte de M091.3 et les diagnostics capteurs.
- [SQLite v3](M046_MIGRATION.md) sépare publications et événements à l’activation du connecteur.
- [Qualification hors ligne](../MILES_M046_QUALIFICATION_REPORT.md) sur bases temporaires et boucle locale.

## [0.1.1] — 2026-12-07

### Corrigé
- A-009: Fix incohérence état ESP32 — `last_error` effacé à la reconnexion
- A-010: Ajout du champ `reconnect_attempts` dans `/api/v1/esp32/status`
- A-014: Normalisation `channel` ↔ `wifi_channel` dans la télémétrie
- A-015: Isolation des tests SQLite avec bases temporaires
- A-013: Mise à jour de la description Swagger/OpenAPI

### Ajouté
- Tests de non-régression pour l'isolation de la base de données
- Champ `reconnect_attempts` dans le modèle ESP32Status

### Modifié
- Version de l'API passée de 0.1.0 à 0.1.1
- Correction du champ `online` dans ESP32Status (valeur par défaut False)
- Gestion améliorée des erreurs dans le client ESP32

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
