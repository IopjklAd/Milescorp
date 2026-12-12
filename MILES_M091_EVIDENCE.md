# MILES — Preuves M091 expurgées

12 décembre 2026 · ESP32 classique · M091

## Reprise M091.1

| Contrôle | Observation |
| --- | --- |
| Référence et matériel | HEAD local et SHA distant identiques au commit M091 au départ. Même ESP32-D0WD-V3 révision 3.1, CP210x et flash 4 Mo. |
| Premier binaire | 1 085 824 octets. Contrôle avant écriture divergent, code 2. Reprise segmentée à 57 600 bauds, code 0. Vérification indépendante après écriture code 0. |
| Nouvelle compilation privée | Code 0, application 1 085 840 octets. Flash 1 085 683 / 1 310 720 octets. RAM statique 61 684 / 327 680 octets. |
| Reprise du second binaire | Transferts groupés code 2, puis contrôle de 45 blocs à 38 400 bauds et 24 confirmations d’écriture. Vérification globale indépendante code 0. |
| Démarrage final observé | Capture de 12 secondes. Un reset ROM et les bannières MILES et ESP32 classique observés après redémarrage séparé. |
| Réseau | IPv4 et identité du périphérique confirmées. Huit réponses HTTP 200 avec deux en-têtes Content-Type identiques chacune. |
| Physique sans capteurs | 64 réponses acceptées par la copie tolérant les doublons identiques, 0 échec et 0 changement inattendu de boot ID. Huit lectures distance indisponibles, état électrique du bouton 0. |

| Route | Réponses acceptées | Médiane (ms) | P95 (ms) | Maximum (ms) |
| --- | ---: | ---: | ---: | ---: |
| `/` | 8 | 214.69 | 2106.16 | 2106.16 |
| `/api/health` | 8 | 49.31 | 146.08 | 146.08 |
| `/api/status` | 8 | 67.88 | 129.63 | 129.63 |
| `/api/ping` | 8 | 47.97 | 81.71 | 81.71 |
| `/api/echo` | 8 | 64.18 | 106.54 | 106.54 |
| `/api/telemetry` | 8 | 54.32 | 352.05 | 352.05 |
| `/api/capabilities` | 8 | 61.0 | 92.07 | 92.07 |
| `/api/sensors` | 8 | 64.58 | 102.26 | 102.26 |

Campagne avec capteurs non terminée. Campagne sans capteurs · 1439 réponses contrôlées avec succès, 1 échecs, 1800.0 s et 0 redémarrage(s) inattendu(s) détecté(s). Fenêtre de 30 minutes atteinte.

### Latences de la campagne de 30 minutes

La campagne de 30 minutes sans capteurs a parcouru les huit routes sur 180 cycles. Le collecteur a accepté 1439 réponses sur 1440, avec 1 délai dépassé sur /api/health. Son code de sortie est 1. L’uptime a progressé et 0 redémarrage inattendu a été détecté. La distance est restée indisponible sur 180 lectures. Aucune intervention sur un capteur n’a été confirmée pendant cette fenêtre.

| Route | Réponses acceptées | Échecs | Médiane (ms) | P95 (ms) | Maximum (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `/` | 180 | 0 | 185.72 | 303.85 | 495.88 |
| `/api/health` | 179 | 1 | 50.31 | 73.91 | 513.4 |
| `/api/status` | 180 | 0 | 54.35 | 94.69 | 419.64 |
| `/api/ping` | 180 | 0 | 47.11 | 69.14 | 232.92 |
| `/api/echo` | 180 | 0 | 50.73 | 71.77 | 505.25 |
| `/api/telemetry` | 180 | 0 | 50.88 | 81.26 | 240.49 |
| `/api/capabilities` | 180 | 0 | 52.25 | 81.41 | 211.5 |
| `/api/sensors` | 180 | 0 | 54.36 | 83.35 | 523.91 |

Les identifiants locaux, l’empreinte du binaire privé, l’adresse IPv4 et les données série brutes restent hors de ces preuves.

## Observations historiques M091

| Contrôle | Observation |
| --- | --- |
| Référence logicielle | Branche `feature/miles-firmware-v0.1.0` et commit de départ `caae4401d12706dac018594e8114be2d6d219b28` confirmés localement et sur GitHub. Les 97 fichiers du sketch hors configuration privée correspondaient aux sources M090. |
| Hôte et transport USB | Windows, CP210x sur COM6, pilote Silicon Laboratories 11.6.0.420. Présence d’une IPv4 et d’une passerelle sur l’hôte. |
| Lecture de la puce | esptool 5.3.1, deux tentatives initiales sans identification. Après passage manuel en BOOT, lecture réussie (code 0) de `ESP32-D0WD-V3` révision 3.1, quartz de 40 MHz. Lecture distincte de la capacité physique, 4 Mo (code 0). |
| Build local | Arduino CLI 1.6.0, core 4.0.0, `esp32:esp32:esp32`, code 0. Flash 1 085 663 / 1 310 720 octets. RAM statique 61 684 / 327 680 octets. Image applicative de 1 085 824 octets. Partitions app0 et app1 de 1 310 720 octets chacune. |
| Intégrité de l’image | SHA-256 contrôlé localement sur la copie applicative destinée à l’écriture. L’empreinte et le binaire du build privé sont conservés localement. |
| Écriture | esptool, code 2 et trois images vérifiées sur quatre. L’image applicative n’a pas été vérifiée. Le précontrôle de la reprise s’est arrêté avant une nouvelle écriture, code 2. |
| Scripts | Huit tests synthétiques du contrôleur HTTP réussis. Syntaxe PowerShell contrôlée pour les deux scripts. |
| Mesures réelles | Démarrage M091, Wi-Fi, routes HTTP, latences et observations des capteurs non établis. La campagne de 30 minutes reste à réaliser. |

Les identifiants réseau et matériels, les journaux UART bruts et les fichiers du build privé sont exclus de ce document. Les tests synthétiques utilisent des fixtures et ne constituent pas une observation du matériel.

[Rapport M091](MILES_M091_HARDWARE_QUALIFICATION_REPORT.md) · [Référence logicielle M090](MILES_QUALIFICATION_EVIDENCE.md)
