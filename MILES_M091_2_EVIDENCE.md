# MILES — Preuves expurgées M091.2

Le banc actualisé a reproduit les 31 doublons sur le code précédent (serveur inchangé, code 1 du validateur). Les 99 assertions historiques de cette exécution sont réussies. Les résultats après correction ci-dessous proviennent du lanceur natif exécuté sur le worktree puis du collecteur physique strict lorsque la carte était disponible.

| Banc natif | Réussies | Échouées |
| --- | ---: | ---: |
| json | 16 | 0 |
| spec | 17 | 0 |
| button | 10 | 0 |
| manager | 42 | 0 |
| pilot | 42 | 0 |
| transport | 34 | 0 |
| extended | 63 | 0 |
| http | 130 | 0 |
| integration | 12 | 0 |

Collecteur Python · 12/12 tests synthétiques. Build privé · code 0, image de 1084672 octets, 1084519 octets de Flash et 61684 octets de RAM statique.

## Observations matérielles

- Avant écriture, le firmware M091.1 joignable a annoncé le même ESP32-D0WD-V3, code de révision 301, et deux Content-Type sur /api/status.
- Intégrité de l’image privée avant transfert · SHA-256 local vérifié sur l’image applicative de 1084672 octets.
- Même ESP32-D0WD-V3 révision 3.1 et flash de 4 Mo identifiés sur COM6 après passage manuel en mode BOOT. Identifiant matériel comparé localement.
- Le 13 décembre 2026, fin du transfert à 38 400 bauds depuis 0x10000. Comparaison indépendante des 1 084 672 octets par `verify-flash` réussie (code 0). Une ligne de reset ROM et les signatures de démarrage MILES et ESP32 classique ont été observées sur 12 secondes.
- Deux tentatives initiales de connexion HTTP ont expiré avant la collecte. La carte a ensuite répondu au réseau local avec une identité conforme à celle du chargeur. Aucune cause établie pour les deux délais.
- Sur 16 secondes, huit cycles complets, 64 réponses conformes, aucun redémarrage détecté. Le correctif du double Content-Type est confirmé sur le matériel dans ce périmètre.
- Distance indisponible sur les huit observations sans valeur inventée. L’entrée bouton à zéro ne prouve pas la présence du bouton.

### Transfert physique interrompu

Le mode automatique a renvoyé 0x13. Après intervention manuelle, le contrôle d’identité et le SHA-256 local ont autorisé le transfert. Sur les 12 blocs acceptés, 10 ont émis une confirmation de vérification après écriture. Pour 0x16000 et 0x3a000, esptool a terminé avec le code 0 sans ce message, avec l’option --skip-flashed active.

| Adresse | Premier essai | Deuxième essai |
| --- | --- | --- |
| 0x2e000 et 0x3a000 | Flux série interrompu, code 2 | Accepté, code 0 |
| 0x40000 | Liaison flash non confirmée, code 2 | Vérifié |
| 0x58000 | Fin des données série, code 2 | Aucune donnée reçue, code 2 |

Après l’arrêt, aucune synchronisation sans reset à 38 400 et 115 200 bauds. La cause physique des interruptions reste indéterminée.

### Deuxième session après passage manuel en mode BOOT

La même carte et le SHA-256 du binaire ont été contrôlés à nouveau. La reprise à 0x58000 a ajouté neuf blocs de 24 Kio avec confirmation de vérification. Les blocs 0x7c000 et 0x88000 ont chacun nécessité un second essai. Au total, 21 blocs consécutifs ont été acceptés, dont 19 avec message explicite de vérification après écriture.

À 0x8e000, les deux essais de 24 Kio ont échoué sur interruption du flux série. Plusieurs lectures d’identité ont également échoué de façon intermittente. Après identification réussie, deux essais réduits à 12 Kio ont signalé la fin des données série. Ces quatre échecs ont renvoyé le code 2. Le CP210x reste visible sous Windows. Cela ne permet pas de conclure à une panne de la mémoire flash ou du câble.

### Reprise du 13 décembre 2026 et vérification globale

Une première lecture série a échoué avant identification réussie. Après les 21 blocs de 24 Kio, la reprise à 0x8e000 a utilisé 47 blocs de 12 Kio au maximum, dernier bloc de 3 328 octets. Sept adresses ont nécessité une seconde tentative pendant cette session (0x8e000, 0xa0000, 0xa3000, 0xa9000, 0xb2000, 0xb8000 et 0xd3000).

Sur les trois sessions, 18 tentatives de blocs ont échoué. Les 68 blocs ont finalement été acceptés, dont 64 avec confirmation explicite après écriture. Les quatre autres (0x16000, 0x3a000, 0x8e000 et 0x91000) ont renvoyé le code 0 sans ce message avec --skip-flashed. Le contrôle final indépendant a porté sur toute l’application. La cause des interruptions série reste ouverte.

### Collecteur HTTP strict sur carte

Le contrôle exige une seule ligne Content-Type, un média conforme et aucune valeur fusionnée. Huit cycles espacés de deux secondes. Les deux délais de connexion de trois secondes précédant la capture sont exclus du tableau. Latences client en millisecondes. Avec huit mesures par route, le P95 au rang supérieur est le maximum.

| Route | Succès | Échecs | P50 | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| `/` | 8 | 0 | 217.61 | 501.57 | 501.57 |
| `/api/health` | 8 | 0 | 60.92 | 82.56 | 82.56 |
| `/api/status` | 8 | 0 | 60.59 | 82.40 | 82.40 |
| `/api/ping` | 8 | 0 | 59.29 | 90.41 | 90.41 |
| `/api/echo` | 8 | 0 | 59.44 | 78.59 | 78.59 |
| `/api/telemetry` | 8 | 0 | 57.89 | 85.85 | 85.85 |
| `/api/capabilities` | 8 | 0 | 73.10 | 78.96 | 78.96 |
| `/api/sensors` | 8 | 0 | 72.13 | 88.85 | 88.85 |

Huit séquences consécutives du bouton à zéro, intervalles entre publications de 2 005 à 2 010 ms, âge maximal de 1 657 ms. Aucune acquisition de distance publiée. Ce relevé ne mesure ni les rebonds du contact ni l’exactitude du télémètre.

### Bouton seul · 13 décembre 2026

Le montage du bouton seul et les appuis ont été confirmés par l’opérateur. Le collecteur strict a interrogé `/api/sensors` avec contrôle de l’absence de distance. Avant les appuis, 20 réponses sur 20 indiquent un état valide à 0. La capture active de 90,01 s contient 664 réponses conformes, zéro échec et zéro redémarrage détecté. La distance est restée indisponible sur les deux captures.

| Appui | Séquence appui → relâchement | Horodatages ESP32 (ms) | Durée entre publications (ms) |
| --- | --- | --- | ---: |
| 1 | 38 → 39 | 73 823 → 75 639 | 1 816 |
| 2 | 41 → 42 | 78 972 → 80 859 | 1 887 |
| 3 | 45 → 47 | 84 959 → 87 342 | 2 383 |

Les 48 publications consécutives (21 à 68) comprennent six transitions, dans l’ordre 0 → 1 → 0 → 1 → 0 → 1 → 0. La séquence 46 republie l’état maintenu. À état constant, les intervalles sont compris entre 2 000 et 2 014 ms. Âge maximal de 1 999 ms. Horodatages croissants à chaque changement de séquence et âge cohérent avec le temps de fonctionnement. Latences HTTP P50 de 49,42 ms, P95 de 270,51 ms et maximum de 1 503,49 ms.

Aucune transition supplémentaire publiée pendant les trois gestes. Le seuil logiciel de 50 ms ne se mesure pas directement par HTTP. La durée entre publications ne mesure pas le délai entre contact électrique et réponse réseau.

### VL53L3CX seul · 13 décembre 2026

Le bouton était débranché selon l’opérateur. Les positions sont estimées, sans mesure à la règle. Le tableau distingue les réponses HTTP des publications distinctes, dédupliquées par séquence et horodatage ESP32. Les statistiques utilisent seulement les publications valides. L’écart type descriptif est calculé avec le diviseur N.

| Situation | HTTP conformes / tentées | Publications valides / observées | Min · médiane · max (mm) | Écart type (mm) | Âge max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · moins de 10 cm | 104/106 | 17/17 | 59 · 60 · 61 | 0,54 | 2 013 |
| A · après redémarrage | 60/60 | 13/13 | 60 · 61 · 61 | 0,46 | 2 018 |
| B · entre 20 et 30 cm | 120/120 | 18/18 | 296 · 297 · 299 | 0,79 | 2 007 |
| Champ en cours de modification | 60/60 | 10/39 | 31 · 663,5 · 909 | — | 1 857 |
| C · espace limité à environ 1 m | 100/100 | 4/76 | 45 · 92 · 131 | — | 1 403 |
| Contrôle sans cible de référence fiable | 100/101 | 31/58 | 479 · 688 · 781 | — | 1 824 |

Au total, 544 réponses conformes sur 547 et trois délais dépassés (deux en A, un au dernier contrôle). Aucun redémarrage inattendu détecté dans ces fenêtres. Le compteur de séquence progresse à chaque acquisition et la publication dépend du changement d’état ou de la période de 2 s. En B, le pas observé est de 41 acquisitions et les publications sont espacées de 2 019 à 2 036 ms. En A, un intervalle atteint 4 084 ms pour 82 acquisitions. La capture ne garantit donc pas la réception de chaque publication.

Après redémarrage commandé sur COM6, les signatures MILES et ESP32 classique, le changement d’identifiant de démarrage et le retour du temps de fonctionnement à une faible valeur confirment la reprise. Aucune ligne de reset ROM captée sur cet essai. À 10 377 ms de fonctionnement, `sensor_absent`, distance et statut nuls. À 19 469 ms, lecture valide de 61 mm, statut 0. Le gestionnaire prévoit une nouvelle tentative après 10 s en état absent. La cause de l’indisponibilité initiale reste ouverte. Les acquisitions confirment le fonctionnement de la chaîne I²C après reprise. Aucune panne électrique provoquée.

En C, 96 réponses sur 100 annoncent une mesure invalide et `reading: null`. Les statuts natifs correspondants sont 7 (66), 1 (26), 14 (2) et 0 (2). Le firmware applique également une borne de 1 à 4 000 mm après contrôle du statut. Les quatre valeurs acceptées au statut 0 sont 131, 45, 56 et 128 mm. Elles ne représentent pas de façon crédible une cible à environ 1 m. Le pilote conserve la première cible. Les traces ne permettent pas d’identifier la surface détectée. Pendant la modification du champ, le statut 12 a également été observé. Au dernier contrôle, une publication invalide sans statut natif a été relevée. L’absence physique de cible ne peut pas être certifiée dans cet espace.

### Deux capteurs · 13 décembre 2026

Le bouton et le VL53L3CX étaient raccordés ensemble. En 120 s, 959/959 réponses strictes de `/api/sensors` et aucun redémarrage détecté. Latence HTTP P50 de 64,67 ms, P95 de 140,78 ms, maximum de 263,89 ms. Le bouton a produit 63 publications consécutives (21 à 83) et six transitions. Les 60 publications de distance portent le statut 0, de 184 à 188 mm, médiane 186 mm. Intervalles observés de 2 016 à 2 043 ms. Les âges maximaux sont de 2 000 ms pour le bouton et 2 018 ms pour le télémètre.

| Appui | Séquences appui → relâchement | Durée publiée (ms) | Acquisitions de distance horodatées pendant le maintien (mm) |
| --- | --- | ---: | --- |
| 1 | 44 → 46 | 2 743 | 187 |
| 2 | 48 → 50 | 3 113 | 186 |
| 3 | 52 → 54 | 3 359 | 186 et 185 |

### Stabilité stricte · huit routes

Un cycle toutes les 10 s durant 1 800,01 s. Le code de sortie 1 reflète une expiration sur `/api/ping` (TimeoutError, délai de 2 s). Les latences client, en millisecondes, sont calculées sur les succès uniquement. L’échec reste dans le dénominateur.

| Route | Succès | Échecs | P50 | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| `/` | 180 | 0 | 196.56 | 308.51 | 522.02 |
| `/api/health` | 180 | 0 | 51.25 | 97.45 | 301.56 |
| `/api/status` | 180 | 0 | 51.21 | 85.29 | 443.04 |
| `/api/ping` | 179 | 1 | 46.00 | 93.48 | 341.81 |
| `/api/echo` | 180 | 0 | 47.18 | 83.31 | 261.17 |
| `/api/telemetry` | 180 | 0 | 47.03 | 84.46 | 689.54 |
| `/api/capabilities` | 180 | 0 | 48.55 | 85.27 | 1146.49 |
| `/api/sensors` | 180 | 0 | 49.31 | 82.04 | 283.57 |

Sur les 180 relevés, 180 séquences distinctes et croissantes par capteur. Âges maximaux de 2 006 ms pour la distance et 2 001 ms pour le bouton. Tous les statuts de distance valent 0, bouton au repos. Distance de 186 mm au premier cycle, 37 mm au cycle 20 et 185 mm au cycle 76. L’opérateur a confirmé un changement de scène. Les compteurs de tentatives et de reconnexions Wi-Fi sont restés à zéro entre les contrôles de début et de fin, avec le même identifiant de démarrage.

Contrôle distinct après la campagne, à un cycle par seconde pendant 12 s. Les 12 appels à `/api/ping` et les 12 appels à `/api/sensors` ont réussi. L’expiration de la campagne initiale reste comptabilisée.

### Reconnexion après blocage puis déblocage MAC · 13 décembre 2026

Intervention signalée par l’opérateur après la campagne de 30 minutes. Identité de la carte vérifiée localement. Les lectures de `/api/status` et de `/api/sensors` confirment la progression des compteurs et la continuité du même démarrage.

| Observation | Temps de fonctionnement (ms) | Tentatives | Reconnexions |
| --- | ---: | ---: | ---: |
| Dernière observation avant la coupure rapportée | 2 172 481 | 0 | 0 |
| Après déblocage | 2 475 373 | 9 | 1 |
| Après les 15 cycles stricts | 2 522 069 | 9 | 1 |

La carte était déjà joignable à la première observation après déblocage. Les intervalles entre relevés ne mesurent ni la durée du blocage ni la latence de reconnexion. Aucun relevé pendant le blocage ne permet de conclure sur la continuité des acquisitions à cet instant.

Collecteur strict, code 0, un cycle toutes les 2 s sur 30 s. Aucun redémarrage observé, 120/120 réponses conformes avec un seul Content-Type. Les 15 relevés des deux capteurs sont valides. Distance de 187 à 189 mm, statut natif 0, 15 séquences distinctes. Bouton au repos, 12 séquences distinctes.

| Route | Succès | P50 (ms) | P95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: |
| `/` | 15/15 | 184.34 | 280.02 | 280.02 |
| `/api/health` | 15/15 | 46.73 | 124.28 | 124.28 |
| `/api/status` | 15/15 | 50.76 | 123.27 | 123.27 |
| `/api/ping` | 15/15 | 46.03 | 68.85 | 68.85 |
| `/api/echo` | 15/15 | 48.32 | 106.71 | 106.71 |
| `/api/telemetry` | 15/15 | 47.45 | 119.45 | 119.45 |
| `/api/capabilities` | 15/15 | 45.71 | 72.83 | 72.83 |
| `/api/sensors` | 15/15 | 44.54 | 76.53 | 76.53 |

Les journaux bruts, la configuration, les empreintes des binaires privés et les identifiants réseau restent hors Git.

[Rapport M091.2](MILES_M091_2_QUALIFICATION_REPORT.md)
