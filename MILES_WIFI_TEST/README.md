# MILES_WIFI_TEST — Diagnostic Wi-Fi ESP32-S3

Ce dossier contient un firmware de diagnostic Wi-Fi autonome pour ESP32-S3,
ainsi qu'un script de test côté PC (Debian 13). Il est **indépendant du reste
du projet MILES** et ne modifie aucun fichier existant.

## Contenu du dossier

| Fichier | Rôle |
|---|---|
| `MILES_WIFI_TEST.ino` | Firmware Arduino pour ESP32-S3 |
| `wifi_config.example.h` | Exemple de configuration Wi-Fi |
| `wifi_config.h` | Configuration Wi-Fi réelle (EXCLU de Git) |
| `test_wifi.py` | Script de test côté PC (Python 3, stdlib uniquement) |
| `README.md` | Ce document |
| `.gitignore` | Exclusion de `wifi_config.h` et artefacts de build |

## 1. Installer le support ESP32 dans Arduino IDE

1. Ouvrir Arduino IDE (2.x recommandé).
2. Aller dans **Fichier > Préférences**.
3. Dans **Gestionnaire de URLs supplémentaires de cartes**, ajouter :
   ```
   https://dl.espressif.com/dl/package_esp32_index.json
   ```
4. Aller dans **Outils > Type de carte > Gestionnaire de cartes**.
5. Rechercher "esp32" et installer **esp32 par Espressif Systems** (version 3.x ou supérieure).

## 2. Sélectionner la carte ESP32-S3

Dans Arduino IDE :
- **Outils > Type de carte** : `ESP32S3 Dev Module` (ou la carte correspondant à votre matériel).
- **Outils > USB CDC On Boot** : `Enabled` (recommandé pour le moniteur série).
- **Outils > Vitesse de montée** : `921600` (ou 115200).
- **Outils > Port** : sélectionner le port série de l'ESP32-S3 une fois branché.

## 3. Configurer les identifiants Wi-Fi

1. Copier `wifi_config.example.h` vers `wifi_config.h` :
   ```bash
   cp wifi_config.example.h wifi_config.h
   ```
2. Éditer `wifi_config.h` et remplacer :
   ```cpp
   #define WIFI_SSID "VOTRE_SSID"
   #define WIFI_PASSWORD "VOTRE_MOT_DE_PASSE"
   ```
   par vos identifiants réels.

> **Important :** `wifi_config.h` est exclu de Git (voir `.gitignore`). Ne jamais le commettre.

## 4. Compiler et téléverser

1. Ouvrir `MILES_WIFI_TEST.ino` dans Arduino IDE.
2. Cliquer sur le bouton **Vérifier** (compilation).
3. Si la compilation réussit, cliquer sur **Téléverser**.
4. Attendre la fin du téléversement.

Le firmware ne utilise que des bibliothèques intégrées au framework Arduino ESP32 (`WiFi.h`, `WebServer.h`). Aucune dépendance externe n'est requise.

## 5. Ouvrir le moniteur série

Dans Arduino IDE :
- **Outils > Moniteur série**
- Débit : **115200 bauds**

Vous devriez voir s'afficher :
```
==============================================
Firmware: MILES_WIFI_TEST
Version: 1.0.0
Model: ESP32-S3
==============================================
MILES Wi-Fi Diagnostic - Demo

Connexion a VOTRE_SSID
Connexion en cours...
Wi-Fi connecte !
--- Informations reseau ---
Adresse IP   : 192.168.1.42
Passerelle   : 192.168.1.1
Masque       : 255.255.255.0
Adresse MAC  : XX:XX:XX:XX:XX:XX
RSSI         : -45 dBm
Canal        : 6
Temps connexion : 1250 ms
--------------------------------
Serveur HTTP sur le port 80
```

## 6. Récupérer l'adresse IP

L'adresse IP s'affiche dans le moniteur série après la connexion Wi-Fi. Elle est également accessible via la route `GET /api/status`.

## 7. Accéder à l'interface web

Ouvrir un navigateur et se rendre sur :
```
http://<IP_ESP32>/
```

Une interface de diagnostic s'affiche avec :
- État de connexion, adresse IP, RSSI, canal
- Temps de fonctionnement, RAM libre, nombre de requêtes, reconnexions
- Bouton de test Ping
- Champ de saisie et envoi de message JSON
- Zone de réponse JSON
- Actualisation automatique toutes les 2 secondes

## 8. Tester les routes avec curl

Depuis le PC (ou tout autre appareil sur le même réseau local) :

```bash
# Santé du fournisseur
curl http://<IP_ESP32>/api/health

# Statut complet
curl http://<IP_ESP32>/api/status

# Test de latence
curl http://<IP_ESP32>/api/ping

# Télémétrie
curl http://<IP_ESP32>/api/telemetry

# Écho JSON (POST)
curl -X POST http://<IP_ESP32>/api/echo \
     -H "Content-Type: application/json" \
     -d '{"test":"hello"}'
```

## 9. Exécuter le script Python sous Debian

```bash
# Se placer dans le dossier
cd MILES_WIFI_TEST

# Vérifier la syntaxe
python3 -m py_compile test_wifi.py

# Lancer le test (remplacer par l'IP réelle de l'ESP32)
python3 test_wifi.py --ip 192.168.1.42

# Exporter les résultats dans un autre fichier
python3 test_wifi.py --ip 192.168.1.42 --export mon_test.csv
```

Le script effectue :
- Une vérification d'accessibilité HTTP
- L'interrogation de toutes les routes API
- Un test POST /api/echo
- 100 requêtes sur `/api/ping` espacées de 500 ms
- Le calcul des latences (min, max, moyenne, médiane, 95e percentile)
- Le taux de réussite et d'échec
- L'export des résultats dans un fichier CSV

## 10. Tester une déconnexion puis une reconnexion

1. Noter l'adresse IP de l'ESP32.
2. Débrancher le câble Ethernet ou désactiver le Wi-Fi sur le point d'accès.
3. Observer le moniteur série : "Wi-Fi déconnecté, tentative de reconnexion..."
4. Rebrancher le réseau.
5. Observer : l'ESP32 se reconnecte automatiquement après `WIFI_RECONNECT_INTERVAL_MS` (10 s par défaut).
6. L'interface web redevient accessible et affiche "Connecté".

## 11. Interpréter les résultats

| Indicateur | Interprétation |
|---|---|
| `rssi` > -60 dBm | Signal excellent |
| `rssi` -60 à -70 dBm | Signal correct |
| `rssi` < -70 dBm | Signal faible, risque de déconnexions |
| Taux de réussite 100 % | Connexion stable |
| Taux de réussite < 95 % | Problème de réseau ou d'interférences |
| Latence > 200 ms | Réseau lent ou congestionné |

## 12. Diagnostiquer les problèmes de réseau

### L'ESP32 ne se connecte pas au Wi-Fi
- Vérifier que `WIFI_SSID` et `WIFI_PASSWORD` sont corrects dans `wifi_config.h`.
- Vérifier que le réseau Wi-Fi est en 2,4 GHz (l'ESP32-S3 ne supporte pas le 5 GHz sur tous les modèles).
- Vérifier la portée du point d'accès.

### L'ESP32 est connecté mais inaccessible depuis le PC
- Vérifier que PC et ESP32 sont sur le même sous-réseau.
- Vérifier qu'aucun pare-feu ne bloque le port 80.
- Vérifier que l'adresse IP affichée dans le moniteur série est bien celle ciblée.

### Le script Python ne rejoint pas l'ESP32
- Vérifier que l'ESP32 est allumé et connecté au Wi-Fi.
- Vérifier l'adresse IP avec `ping <IP_ESP32>`.
- Vérifier que `curl http://<IP_ESP32>/api/ping` fonctionne.

### Isolation client Wi-Fi (client isolation)
Certains routeurs Box/FAI activent l'"isolation client" qui empêche deux appareils Wi-Fi de communiquer entre eux. Si le PC ne peut pas joindre l'ESP32 alors que tous deux sont sur le même Wi-Fi :
- Désactiver l'isolation client dans la configuration du routeur.
- Ou connecter le PC en Ethernet filaire sur le même routeur.

### Le firmware ne compile pas
- Vérifier que le support ESP32 est installé dans Arduino IDE.
- Vérifier que `wifi_config.h` existe et contient des définitions valides.
- Vérifier que le type de carte est bien une carte ESP32-S3.

## 13. Limites techniques

- Le serveur HTTP est destiné **uniquement à un réseau local de confiance**. Il ne doit pas être exposé sur Internet.
- Aucune authentification n'est implémentée sur les routes HTTP.
- Le firmware ne chiffre pas les communications (HTTP simple, pas HTTPS).
- La clé Wi-Fi est stockée en clair dans `wifi_config.h` (fichier non committé).
- Le serveur WebServer de l'ESP32 gère une requête à la fois ; les requêtes concurrentes peuvent être mises en attente.

## 14. Instructions de téléversement (résumé)

1. Cloner ou copier ce dossier sur le PC.
2. Configurer `wifi_config.h`.
3. Ouvrir `MILES_WIFI_TEST.ino` dans Arduino IDE.
4. Sélectionner la carte ESP32-S3 et le port série.
5. Cliquer sur Téléverser.
6. Ouvrir le moniteur série à 115200 bauds.
7. Noter l'adresse IP affichée.
8. Tester avec le navigateur ou le script Python.

## 15. Tests matériels restant à effectuer

- [ ] Téléversement sur un véritable ESP32-S3.
- [ ] Vérification de la connexion Wi-Fi 2,4 GHz.
- [ ] Test de la reconnexion après déconnexion physique du routeur.
- [ ] Test de la latence HTTP sur le réseau cible.
- [ ] Test du script Python sous Debian 13.
- [ ] Vérification de la stabilité sur une durée prolongée (plusieurs heures).

## Verdict

**NON VALIDÉ (matériel)** — Le code est écrit et syntaxiquement cohérent, mais aucun test matériel réel n'a été effectué (pas d'ESP32-S3 physique disponible dans cet environnement). La compilation et les tests sur matériel restent à réaliser avant validation finale.
