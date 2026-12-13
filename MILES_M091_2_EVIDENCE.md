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

Les essais du VL53L3CX et du montage simultané sont reportés en attendant la soudure des broches. Aucun résultat de stabilité de 30 minutes avec les deux capteurs ni de reprise Wi-Fi contrôlée.

Les journaux bruts, la configuration, les empreintes des binaires privés et les identifiants réseau restent hors Git.

[Rapport M091.2](MILES_M091_2_QUALIFICATION_REPORT.md)
