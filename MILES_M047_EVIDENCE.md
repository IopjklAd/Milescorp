# M047 · Preuves expurgées du 19 décembre 2026

[Rapport](MILES_M047_QUALIFICATION_REPORT.md) · [Intégration et reproduction](MILES_M047_INTEGRATION.md)

## Contrôles sur PC

| Campagne | Réussites | Durée |
|---|---:|---:|
| Historique M043 | 325/325 | 21,171 s |
| M046 | 103/103 | 5,11 s |
| M046.1 | 47/47 | 1,27 s |

475 vérifications logicielles. Les deux dernières suites pytest affichent respectivement 183 et 66 avertissements. Les exercices sur données synthétiques restent séparés du banc physique.

## Captures physiques

Heures UTC du PC. Les premières fenêtres se chevauchent, leurs totaux ne doivent pas être additionnés. Les appels de préparation, de contrôle de péremption, du connecteur et de relecture exhaustive sont hors de ces compteurs. Succès si réponse HTTP acceptée et contrôles du collecteur réussis. Une réponse explicite d’indisponibilité reste une réponse HTTP exploitable.

| Fenêtre | Début UTC | Durée s | API réussies / tentées | Directes réussies / tentées | Lignes au début et à la fin |
|---|---|---:|---:|---:|---:|
| first | 08:58:45.044 | 180.009 | 1904/1904 | 24/36 | 36 → 180 |
| gestes | 09:01:14.174 | 240.138 | 3337/3337 | 40/48 | 132 → 434 |
| reprises | 09:04:20.504 | 141.644 | 936/936 | 23/29 | 412 → 568 |
| reset | 09:07:14.650 | 74.618 | 505/505 | 14/15 | 603 → 679 |
| endurance | 09:08:33.301 | 1811.193 | 5733/5733 | 302/302 | 685 → 3370 |

### Événements vérifiables

- Première sonde sans réponse. Au premier démarrage observé, télémètre absent et PIR en préchauffage. La première série ne prouve pas le raccordement des modules. Les trois sources deviennent valides au démarrage suivant.
- Bouton, séquence 32 à 0, puis même séquence périmée à valeur nulle, puis séquence 36 valide. Dix publications conservées au premier redémarrage de l’API. Au second, 571 lignes avant arrêt, 593 relues après reprise dont les anciennes.
- Après la campagne, l’opérateur a confirmé cinq appuis effectués pour trois demandés. Cette précision concorde avec les compteurs d’origine. Fenêtre gestes, bouton 0 → 1 → 0 → 1 → 0 aux séquences observées 49, 77, 78, 79, 83 sur les changements et le point initial. Les séquences 68 et 70 en base sont déjà au repos. Les diagnostics directs de la carte comptent cinq appuis et cinq relâchements. IR de 0/0 à 5/5, réception inconnue. LED commandée active sur 16 instantanés, inactive sur 446. PIR de 0 à 1 en séquence 25 et retour à 0 en 28, puis autres transitions. Distance valide observée entre 15 et 542 mm pendant cette fenêtre.
- Blocage MAC annoncé par l’opérateur. Six échecs du connecteur dans la fenêtre reprises, 32 lectures de dernière valeur indisponible par capteur. Reprise avec le même démarrage. Aucun délai précis depuis le déblocage humain ne peut être déduit.
- RESET physique confirmé. Première publication du troisième démarrage à 4 685 ms de fonctionnement. PIR en préchauffage puis valide à 61 320 ms. IR revenu à 0/0. Des distances de 1 à 13 mm ont été déclarées valides pendant la fenêtre reset. La cohérence de la scène est rapportée par l’opérateur, sans étalon.

## Endurance

Latences en ms sur les succès, de l’appel HTTP au retour du corps pour l’API, décodage du protocole inclus pour la lecture directe. Les vérifications SQLite se font après chronométrage. Médiane puis rang supérieur pour P95 et P99. Le connecteur effectue ses propres requêtes en plus des sondes.

| Route ou groupe | Succès | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| API complète | 5733 | 1.267 | 3.051 | 4.573 | 52.313 |
| inventaire | 302 | 1.945 | 3.182 | 4.207 | 4.411 |
| /availability | 302 | 1.006 | 1.84 | 2.686 | 3.386 |
| /button_01 | 302 | 1.293 | 2.502 | 3.79 | 15.713 |
| /button_01/history?limit=3 | 302 | 1.558 | 2.712 | 4.024 | 15.535 |
| /button_01/last | 603 | 1.028 | 1.869 | 2.57 | 15.971 |
| /connector/actuators | 603 | 1.092 | 2.045 | 2.691 | 4.722 |
| /connector/status | 603 | 2.061 | 3.112 | 5.148 | 19.916 |
| /distance_01 | 302 | 1.232 | 2.516 | 3.275 | 3.84 |
| /distance_01/history?limit=3 | 302 | 1.379 | 2.353 | 3.673 | 5.191 |
| /distance_01/last | 603 | 0.946 | 1.785 | 3.054 | 8.348 |
| /motion_01 | 302 | 1.25 | 2.579 | 3.157 | 29.351 |
| /motion_01/history?limit=3 | 302 | 1.415 | 2.543 | 3.89 | 5.688 |
| /motion_01/last | 603 | 0.976 | 1.786 | 2.461 | 6.732 |
| /telemetry | 302 | 3.157 | 5.546 | 8.518 | 52.313 |
| direct | 302 | 146.839 | 302.467 | 691.684 | 995.385 |

Les âges ci-dessous sont ceux des publications uniques à l’ingestion en ms. Les correspondances comparent à chaud les réponses directes aux lignes déjà présentes pour la même clé. Une lecture plus récente ou sans ligne correspondante reste non comparable.

| Capteur | Lignes | P50 | P95 | P99 | Max | Identiques | Écarts | Non comparables |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| distance_01 | 884 | 606.5 | 1195 | 1497 | 1913 | 219 | 0 | 83 |
| button_01 | 898 | 617.0 | 1184 | 1442 | 1933 | 208 | 0 | 94 |
| motion_01 | 903 | 598 | 1182 | 1314 | 1828 | 233 | 0 | 69 |

### Journal des incidents

Délais du connecteur enregistrés dans SQLite sur tout le banc. Une ligne regroupe les tentatives consécutives du même incident. La fin est le retour connecté ou la première publication d’un nouveau démarrage. Les numéros de démarrage sont des indices SQLite locaux.

| Début UTC | Retour UTC | Démarrage | Cause signalée | Durée observée s |
|---|---|---|---|---:|
| 08:56:29.463 | 08:56:37.546 | 1 → 1 | timeout | 8.083 |
| 08:57:53.484 | 08:57:58.284 | 1 → 1 | timeout | 4.8 |
| 08:58:06.068 | 08:58:07.044 | 1 → 1 | timeout | 0.976 |
| 08:58:10.299 | 08:58:11.427 | 1 → 1 | timeout | 1.128 |
| 08:58:18.460 | 08:59:46.899 | 1 → 2 | timeout | 88.44 |
| 08:59:55.204 | 08:59:56.231 | 2 → 2 | timeout | 1.027 |
| 09:00:06.707 | 09:00:07.674 | 2 → 2 | timeout | 0.967 |
| 09:00:11.588 | 09:00:12.457 | 2 → 2 | timeout | 0.869 |
| 09:00:19.260 | 09:00:20.198 | 2 → 2 | timeout | 0.938 |
| 09:00:41.114 | 09:00:42.074 | 2 → 2 | timeout | 0.959 |
| 09:00:51.562 | 09:00:52.522 | 2 → 2 | timeout | 0.96 |
| 09:01:42.301 | 09:01:43.280 | 2 → 2 | timeout | 0.979 |
| 09:03:32.032 | 09:03:34.483 | 2 → 2 | timeout | 2.451 |
| 09:04:24.495 | 09:05:02.828 | 2 → 2 | timeout | 38.333 |
| 09:06:58.575 | 09:07:00.807 | 2 → 2 | timeout | 2.233 |
| 09:07:18.612 | 09:07:22.052 | 2 → 3 | timeout | 3.439 |
| 09:11:38.115 | 09:11:40.178 | 3 → 3 | timeout | 2.063 |

Erreurs des sondes par fenêtre, temps en secondes depuis son début.

- first direct ConnectTimeout · 2.126, 7.21, 12.286, 17.339, 22.452, 27.507, 32.573, 37.641, 42.701, 47.758, 52.86
- first direct ReadTimeout · 88.607
- gestes direct ReadTimeout · 42.753
- gestes direct ConnectTimeout · 190.165, 195.312, 200.449, 205.59, 210.743, 215.902, 221.044
- reprises direct ConnectTimeout · 7.167, 12.23, 17.29, 22.316, 27.37, 32.446
- reset direct ConnectTimeout · 7.148

## État final de la base physique

| Démarrage | Capteur | Validité | Nombre | Min | Max |
|---|---|---|---:|---:|---:|
| 1 | button_01 | valid | 22 | 0 | 0 |
| 1 | motion_01 | valid | 14 | 0 | 0 |
| 2 | button_01 | valid | 194 | 0 | 1 |
| 2 | distance_01 | valid | 194 | 11 | 542 |
| 2 | motion_01 | valid | 181 | 0 | 1 |
| 3 | button_01 | valid | 940 | 0 | 0 |
| 3 | distance_01 | valid | 927 | 1 | 12 |
| 3 | motion_01 | valid | 918 | 0 | 1 |

## Contrôles de clôture

- La relecture HTTP avec borne fixe a comparé 1 120 distances, 1 156 états du bouton et 1 112 états PIR, soit 3 388 lignes. Les totaux, minima, maxima, moyennes et dernières dates par capteur concordent avec SQLite. Deux lignes supplémentaires ont été inscrites avant l’arrêt et sont couvertes par le contrôle SQLite seul.
- Après arrêt, 3 390 lignes d’origine real, 1 113 correspondances dans esp_motion et aucune ligne dans sensor_readings. Résultat de integrity_check égal à ok, zéro violation de clé étrangère, zéro groupe dupliqué par démarrage, capteur, époque et séquence.
- Pendant l’endurance, les compteurs du connecteur passent de 76 à 1 536 succès, de 2 à 3 échecs et de 114 à 2 799 insertions. Les 1 460 trames successives observées contenaient trois capteurs en ligne. Sur 4 380 observations, 2 685 insertions et 1 695 répétitions. Aucune erreur d’acquisition des sorties. Sur 603 consultations des diagnostics, 590 disponibles, 12 en attente et une en timeout. Sur les 590 disponibles, IR à 0/0 sans faute et LED commandée éteinte.
- Les 660 correspondances immédiates du tableau ont été complétées après la capture. Sur le troisième démarrage, recherche par capteur, séquence et instant, comparaison de la validité et de la valeur. Distance 302/302 et bouton 302/302 identiques. PIR 299 identiques et trois sans clé commune. Aucun écart sur les lignes comparables.
- Mesures système sur les échantillons internes à la fenêtre, espacés d’environ une seconde. Temps CPU de 1,859375 à 29,125 s en 1 809,95 s. Mémoire résidente de 2 994 176 à 72 994 816 octets. Ensemble des fichiers de base avec WAL et mémoire partagée de 2 211 008 à 4 935 376 octets. La croissance logique de 540 672 octets provient des compteurs de pages aux bornes exactes de la capture.
- Les traces privées, identités de carte et bases SQLite restent hors Git. Les tableaux contiennent les résultats agrégés et les incidents expurgés.
