# M092 · Preuves expurgées

13 décembre 2026 · [Rapport](MILES_M092_QUALIFICATION_REPORT.md) · [Banc natif](hardware/packages/esp32-classic/native_qualification/README.md) · [Collecteur](hardware/packages/esp32-classic/hardware_qualification/README.md)

## Références contrôlées avant intervention

- Firmware local et distant `ab4eabcc415463712a535b5a8d082f0da93ead01`.
- API locale et distante `6b5ebd3ca43b57d24ed710e430ac8078f185c3b1`. Consultation uniquement.
- Travail isolé sur export Git du paquet ESP32 classique. Le sketch ne contient ni en-tête Wi-Fi privé ni option de build locale. Les changements de production portent sur le sketch, la configuration, les types, HTTP, le PIR, l’IR et la LED.

## Rejeux natifs sur Windows

| Campagne | M091.3 | M092 |
|---|---:|---:|
| JSON | 16 | 16 |
| Spécification | 17 | 17 |
| Bouton | 10 | 10 |
| Gestionnaire VL53 | 42 | 42 |
| Pilote | 42 | 42 |
| Transport | 34 | 34 |
| Transport étendu | 74 | 74 |
| HTTP | 130 | 157 |
| Périphériques | — | 20 |
| Intégration du sketch | 12 | 21 |
| **Réussis** | **377** | **433** |
| **Échecs sur les exécutions finales** | **0** | **0** |

Le rejeu historique précède les changements. Les assertions portant sur le nombre de routes, le profil et l’inventaire changent explicitement dans le candidat. Elles attendent neuf routes, dev.2, la version 1.1 et trois entrées. Le banc d’intégration lie les trois gestionnaires PIR, LED et IR de production. Les interfaces matérielles du temps, des GPIO, de RMT, du port série, de Wire, du cœur ST et du réseau sont simulées.

Le banc de périphériques couvre entre autres le débordement de l’horloge, l’absence déclarée du PIR, l’expiration de l’armement, la saturation d’une ligne série, une commande invalide ou partielle, la vérification des 32 bits NEC et des durées de consigne, l’exclusion d’un second envoi et les défauts RMT. Un essai négatif séparé sur copie jetable a remplacé GPIO27 par GPIO4. Le compilateur a rejeté le conflit par `static_assert`.

Couverture GCOV du seul banc périphériques, hors contributions du banc d’intégration.

| Source | Lignes exécutées | Branches prises au moins une fois |
|---|---:|---:|
| motion_manager.cpp | 93,10 % | 58,82 % |
| ir_manager.cpp | 97,06 % | 83,33 % |
| led_manager.cpp | 100 % | 87,50 % |

### Collecteur indépendant

Référence 12 tests en 0,003 s, OK. Candidat 18 tests en 0,401 s, OK. Le banc provoque notamment une expiration et vérifie que le bilan en conserve la trace. Les erreurs des doubles sont attendues dans ces cas négatifs.

Relecture hors ligne, neuf résultats de route acceptés, zéro refus. Huit corps issus des gestionnaires compilés, réponse echo synthétisée pour la sonde. Dix-neuf instantanés issus de la boucle du sketch passent les contrôles d’identité, de structure et de progression. Dans le scénario à horloge artificielle, la première lecture du PIR intervient à 60 030 ms, le changement à 60 080 ms et le retour à 62 111 ms. Ce sont des points d’injection virtuels. Les durées de cette relecture ne mesurent aucune latence radio.

### Compilation et incidents

- Le premier lancement du script depuis Windows PowerShell a échoué à résoudre son chemin par défaut. Reprise avec chemin du firmware explicite. Le premier candidat a échoué en compilation native et ESP32 sur deux méthodes dupliquées dans `http_server.h`. Suppression des déclarations en double, puis rejeu natif et compilation propre réussis. Avertissements de paramètres inutilisés dans la plateforme ST native.
- Cible `esp32:esp32:esp32`, core 4.0.0, compilation Arduino CLI avec `--clean`, Wi-Fi d’exemple. Comparaison de 97 sources et en-têtes de l’export avec la copie de compilation en tenant compte des directives de ligne, prototypes automatiques, fins de ligne et ligne vide ajoutée au sketch. Aucun écart restant.
- Un premier lancement du compilateur isolé pour IRremote a échoué avec WinError 623. En utilisant explicitement l’exécutable Xtensa, la compilation objet d’un essai `IrSender.begin` et `sendNEC` en émission seule, sans LED de retour, réussit avec IRremote 4.4.1. Ni édition de liens de cet essai ni essai électrique. Le binaire livré à la qualification logicielle utilise RMT directement.

```text
Sketch uses 1091260 bytes (83%) of program storage space. Maximum is 1310720 bytes.
Global variables use 61868 bytes (18%) of dynamic memory, leaving 265812 bytes for local variables. Maximum is 327680 bytes.
```

Image applicative d’exemple, 1 091 424 octets sur disque. SHA-256 `2110e18c573a28399893155d9d17d921af3499b64f3bd59c350d6d5b0cb5cb2a`. Cette empreinte ne s’appliquera pas à la future compilation privée.

## Reproduction

Depuis `hardware/packages/esp32-classic`, employer les chemins explicites de Python et de la sortie locale si nécessaires. Le lanceur inclut la compilation propre, ou accepte `-NativeOnly`. L’argument du rejeu désigne le répertoire de résultats créé par le lanceur.

```powershell
.\native_qualification\run_qualification.ps1 -Firmware .\MILES_FIRMWARE
Set-Location .\hardware_qualification
python -B -m unittest -v
python -B replay_m092.py <dossier-de-resultats-natifs>
```

**Aucune preuve physique M092 à ce stade.** Aucun binaire, identifiant, chemin privé, journal réseau brut ou configuration locale à publier.

## M092-A · Vérification croisée hors émission

Base firmware 99b7912bce63eb805d97ec2e9bf8099489d51bd0. Schémas constructeur lus pour SEN0378 V1.0, Grove 101020793 et Grove IR v1.1. Le [plan](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) répertorie les contacts et les conditions. La correction de 330 à 220 Ω porte uniquement sur le commentaire de hardware_config.h. Sorties du préprocesseur GCC identiques avant et après correction. Aucun nouveau build ESP32 revendiqué.

Le banc [test_peripherals.cpp](hardware/packages/esp32-classic/native_qualification/peripherals/test_peripherals.cpp) a été recompilé avec les trois gestionnaires de production, le double Arduino et le double RMT. Résultat ciblé de 25 réussites et zéro échec. Les cinq contrôles ajoutés vérifient le rejet du format d’adresse historique, la soumission unique, les durées et bits chronologiques de Volume +, le mot brut LSB et la fin locale sans répétition. Les autres campagnes du candidat précédent n’ont pas été relancées.

Vérification indépendante avec la fonction computeNECRawDataAndChecksum extraite sans changement de la bibliothèque locale IRremote 4.4.1 et son propre LongUnion.h, compilée avec GCC sur PC. SHA-256 du fichier ir_NEC.hpp local `7c18f4526d868a97dfafeb58671ecb1ece2e3d69e2d6c9769c5f43cfa8fd81db`. Le sens LSB a été vérifié dans NECProtocolConstants et IRSend.hpp. La colonne first affiche les 32 bits successifs dans l’ordre chronologique.

```text
0004 02 raw=FD02FB04 first=20DF40BF
0004 08 raw=F708FB04 first=20DF10EF
20DF 10 raw=EF1020DF first=FB0408F7
```

Trois comparaisons conformes. Test de calcul et contrôle des symboles avant émission uniquement. Aucun port série, téléversement, signal optique, changement de câblage ou mesure de tension. [Références IR et limites](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md).

## M092-B · 14 décembre 2026 · Vérification du plan de raccordement

L’opérateur confirme le SEN0378 et un départ carte hors tension sans périphérique. Comparaison des sources de M091.3 (ab4eabc) avec M092-A (4988575). Les affectations des six GPIO historiques sont inchangées. Aucun écart sur les gestionnaires du bouton et du VL53L3CX ni sur son pilote embarqué. GPIO27 est ajouté pour le PIR. Le [tableau](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) précise l’ordre et distingue la broche GPIO1 du capteur de la console série.

Mise à jour documentaire uniquement. Les contrôles portent sur les affectations, les liaisons et le diff. Ni nouvelle compilation, ni test physique, ni confirmation de la capacité en courant du régulateur. Le verdict matériel reste PARTIAL.

## M092-C · 14 décembre 2026 · Installation et banc à quatre périphériques

### Identification et contrôle de l’image

Référence du firmware et du suivi avant installation, `0a126e2db81a74e3f00dfdb20bcca097754ec6ae` sur la branche autorisée, identique en local et à distance. API au même commit que dans l’audit initial, modifications locales préservées. Pas de modification du code embarqué pour cette étape. L’opérateur a confirmé le câblage du SEN0378, du bouton, du PIR et de la LED. IR débranché.

- Avant écriture, trois réponses de l’ancienne application sur le banc. Bouton et distance valides. Ce contrôle identifie la cible et ne qualifie pas M092.
- Compilation propre sur ESP32 classique avec le cœur 4.0.0 et la configuration privée. Occupation de 1 091 260 / 1 310 720 octets de programme et 61 868 / 327 680 octets de variables globales. Image applicative de 1 091 424 octets.
- Premier contrôle des sources interrompu par la prise en compte de fichiers générés. Après séparation des sorties de compilation, concordance des 99 entrées suivies, de l’en-tête local et des empreintes SHA-256 des trois copies de l’image privée. Somme de contrôle et empreinte interne valides. Partition d’application inchangée à `0x10000`, capacité `0x140000`.
- Autorisation explicite. Démarrage normal lors de la synchronisation automatique, passage manuel en BOOT. Contrôle de l’identité sur COM6, ESP32-D0WD-V3 révision 3.1, flash 4 Mo. Deux échecs au premier bloc à 38 400 bauds (code 2, zéro bloc accepté). Deux diagnostics sans données série. À 115 200 bauds, identité reconfirmée, premier bloc différent de l’image attendue avant transfert.
- 89 blocs écrits et vérifiés à 115 200 bauds, blocs de 12 288 octets sauf le dernier. Comparaison indépendante par `esptool verify-flash` sur toute la longueur du binaire, code de sortie 0. Ni chargeur ni table de partitions réécrits. Une ligne de reset ROM, messages du candidat et de la cible classique observés, puis retour HTTP. Aucune commande IR.

### Méthode et démarrage

Appels directs depuis Windows avec les fonctions strictes du [collecteur](hardware/packages/esp32-classic/hardware_qualification/check_http.py), indépendamment de M046. Identité contrôlée localement. Chaque fenêtre conserve les erreurs. Les durées indiquent l’écart entre les départs de la première et de la dernière requête. P50 par médiane, P95 et P99 par rang supérieur sur les succès uniquement, en ms. Sur 40 observations le P99 est le maximum. Les temps HTTP incluent le transport et ne mesurent pas la latence entre le geste et la lecture du GPIO.

Premier passage de 80,635 s, 40 tours. 359 succès sur 360 (99,72 %). Seul échec à +1,018 s sur `/api/health`, délai de 2 s dépassé. P50 globale 77,03 ms, P95 360,23 ms, P99 532,24 ms, maximum 560,65 ms. Tas libre observé entre 209 244 et 212 876 octets, dernière observation 209 568. Temps de fonctionnement aux lectures des capteurs de 19 019 à 98 625 ms.

| Route | Succès / essais | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| `/` | 40 / 40 | 77,60 | 221,32 | 554,47 | 554,47 |
| `/api/actuators` | 40 / 40 | 68,83 | 291,78 | 523,99 | 523,99 |
| `/api/capabilities` | 40 / 40 | 83,32 | 224,93 | 505,31 | 505,31 |
| `/api/echo` | 40 / 40 | 72,13 | 165,32 | 266,56 | 266,56 |
| `/api/health` | 39 / 40 | 72,69 | 174,07 | 229,62 | 229,62 |
| `/api/ping` | 40 / 40 | 68,20 | 196,82 | 309,45 | 309,45 |
| `/api/sensors` | 40 / 40 | 195,18 | 477,81 | 536,42 | 536,42 |
| `/api/status` | 40 / 40 | 77,48 | 414,33 | 560,65 | 560,65 |
| `/api/telemetry` | 40 / 40 | 81,12 | 360,96 | 365,87 | 365,87 |

Les 40 réponses capteurs contiennent les trois entrées. PIR indisponible sur 20 réponses puis 20 publications valides à zéro. Première publication à 60 198 ms, séquence 1 sans horodatage de changement. Bouton au repos sur 40 réponses pour 39 publications distinctes. Distance invalide sur 40 publications (22 statuts 4 et 18 statuts 7). LED commandée éteinte sur 40 réponses.

Deuxième fenêtre de 65,411 s au repos, 248/248 succès sur les routes capteurs et actionneurs. Les 124 réponses capteurs contiennent 33 publications bouton et 34 PIR, toutes au repos. Intervalle médian de 2 008 ms entre deux publications consécutives pour chacune des entrées binaires. Âges maximaux de 1 997 ms pour le bouton et 1 995 ms pour le PIR. Les 124 publications de distance observées sont invalides (48 statuts 4, 76 statuts 7), âge maximal 32 ms. La séquence passe de 2 171 à 3 489 en 65 110 ms de temps capteur. Les incréments entre interrogations ne donnent pas accès au contenu des acquisitions intermédiaires.

Le pilote nomme les statuts 4 `OUTOFBOUNDS_FAIL` et 7 `WRAP_TARGET_FAIL`. La valeur JSON reste nulle pour les lectures invalides. Ces statuts ne suffisent pas à déterminer la cause physique.

### Fenêtre de contrôle des entrées et sorties

Durée 210,48 s. Les requêtes capteurs puis actionneurs se succèdent. Leurs instants d’observation diffèrent. Les 1 090 requêtes ont abouti.

| Route | Succès / essais | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| `/api/actuators` | 545 / 545 | 69,26 | 235,42 | 337,88 | 929,83 |
| `/api/sensors` | 545 / 545 | 140,07 | 496,22 | 596,25 | 734,34 |

- Bouton, 106 publications distinctes, âge maximal 2 000 ms. Aucun appui observé.
- PIR, 106 publications distinctes, âge maximal 1 998 ms. Aucun mouvement signalé.
- Distance, 545 publications distinctes, âge maximal 41 ms. Aucune réponse valide sur 545. Répartition des lectures par code natif, 293 fois le statut 4, 252 fois le statut 7.
- LED commandée éteinte sur les 545 réponses.

Protocole proposé à l’opérateur pendant la fenêtre, cible mate vers 20 à 30 cm, trois appuis de 2 s séparés de 3 s, trois passages espacés devant le PIR et observation de la LED. Ni la cible ni les gestes ne sont confirmés pendant cette fenêtre. Aucun changement de niveau enregistré. Aucun délai de réaction physique ne peut être calculé. Les séquences bouton 116 à 221 et PIR 86 à 191 sont continues. Intervalles médians de 2 007 et 2 010 ms respectivement. Aucune distance valide pour étudier une variation ou une interférence.

### Bilan des trois fenêtres

1 697 succès sur 1 698 requêtes (99,94 %). 709 réponses capteurs. Aucune valeur périmée observée, aucun changement de démarrage détecté à l’intérieur des fenêtres. Les contrôles de progression n’ont signalé ni collision ni inversion. Le diagnostic IR est resté désarmé, sans défaut ni envoi sur les 709 réponses actionneurs. Les pauses entre fenêtres sont exclues. Ces relevés discontinus ne constituent pas la campagne de 30 minutes à cinq périphériques.

## M092-D · 14 décembre 2026 · Cibles et mouvements

Base locale et distante vérifiée `74e622f55d996b590de342ccb36015d801a5a366`. Même application dev.2, aucun nouveau téléversement. Le montage à quatre périphériques est conservé, sans IR. L’opérateur signale une première cible à environ 10 cm et confirme les gestes demandés (trois appuis puis passages devant le PIR). La deuxième position est annoncée à environ 27 cm à la règle, maximum disponible, avec incertitude non quantifiée. L’opérateur confirme avoir vu la LED verte s’allumer et s’éteindre avec le bouton et le PIR. Capture HTTP directe par le même collecteur strict que pour M092-C, avec alternance capteurs et actionneurs. Les états du PIR, du bouton et du télémètre proviennent d’une réponse commune.

Durée entre les départs de la première et de la dernière requête, 240,127 s. Temps de fonctionnement aux lectures des capteurs de 827937 à 1067905 ms. 1234 succès sur 1234 requêtes. Les quantiles suivent la convention de M092-C.

| Route | Succès / essais | P50 (ms) | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| `/api/actuators` | 617 / 617 | 69,74 | 185,86 | 426,36 | 711,84 |
| `/api/sensors` | 617 / 617 | 133,15 | 506,44 | 755,4 | 946,92 |

| Entrée | Publications distinctes | Relectures | Séquences | Âge max (ms) |
|---|---:|---:|---|---:|
| Distance | 132 | 485 | 16729 à 21595 | 2012 |
| Bouton | 123 | 494 | 413 à 535 | 2000 |
| PIR | 132 | 485 | 391 à 523 | 2030 |

**Distance** — 127 publications valides de 144 à 398 mm, médiane 159 mm, écart type descriptif 69,18 mm. Intervalle médian de 2024 ms entre les publications observées. Déduplication par couple séquence et horodatage. Le pilote incrémente sa séquence d’acquisition même entre deux publications. Une répétition HTTP ne représente pas une nouvelle mesure.

**Transitions** — temps de fonctionnement en ms suivi du nouvel état logique. Le premier état de chaque entrée est exclu des transitions. Les durées portent sur les niveaux publiés, sans mesure du délai entre geste et détection.

- Bouton, 924119 → 1, 927222 → 0, 928072 → 1, 931277 → 0, 931848 → 1, 934731 → 0.
- PIR, 839501 → 0, 848615 → 1, 852670 → 0, 881711 → 1, 884268 → 0, 888337 → 1, 891070 → 0, 894327 → 1, 899400 → 0, 901325 → 1, 905078 → 0, 907627 → 1, 913301 → 0, 916837 → 1, 921943 → 0, 935827 → 1, 944457 → 0, 957950 → 1, 960392 → 0, 972058 → 1, 977865 → 0, 982060 → 1, 984548 → 0, 1011486 → 1, 1018781 → 0, 1022106 → 1, 1034113 → 0, 1037243 → 1, 1043527 → 0, 1045491 → 1, 1050390 → 0, 1053581 → 1.

**Coexistence** — 267 réponses avec mouvement et distance valide, 25 avec appui et distance valide. Commande LED active sur 292 diagnostics sur 617. Pour limiter le décalage entre routes, seuls les diagnostics immédiatement encadrés par deux lectures identiques du couple bouton et PIR sont comparés. L’ordre LED correspond au OU logique des deux entrées dans 578 cas sur 578. L’IR est resté désarmé, sans envoi ni défaut. Aucun redémarrage détecté, aucune valeur périmée observée.

### Interprétation et limites

| Fenêtre relative | Réponses capteurs | Publications de distance valides / distinctes | Min / médiane / max (mm) | Écart type descriptif (mm) |
|---|---:|---:|---|---:|
| 0 à moins de 120 s, cible proche | 313 | 60 / 60 | 144 / 151 / 162 | 3,90 |
| 180 s à la fin, cible éloignée | 152 | 31 / 31 | 274 / 284 / 302 | 6,72 |

Les deux fenêtres sont choisies après observation, avec déduplication séparée. Le déplacement et la stabilisation restent dans le bilan global. Sur 617 réponses de distance, 612 valides au statut 0 et cinq invalides masquées. À +153,913 s le statut natif est 7, puis 4 à +158,803, +160,520, +160,870 et +167,557 s. La médiane augmente de 133 mm entre fenêtres. Une cible estimée à 10 cm ne permet ni d’attribuer un biais de 51 mm au capteur, ni de justifier un étalonnage. La dispersion peut inclure des mouvements de la scène.

Les trois appuis durent 3 103, 3 205 et 2 883 ms, séparés de 850 et 571 ms de relâchement. Aucun front supplémentaire publié. Les séquences bouton sont continues. Les gestes ne suivent pas exactement les durées proposées. Cette observation est compatible avec le filtrage, sans mesure électrique des rebonds.

Le PIR est déjà actif au début et actif à la fin. Entre les deux, 15 cycles complets observés, de 2 442 à 12 007 ms à l’état haut. Les temps de changement sont cohérents avec les fronts observés. La séquence 509 n’a pas été lue entre 508 et 510. Il est impossible d’attribuer chaque cycle à un passage précis. Aucun appel n’a capturé bouton et PIR actifs au même instant.

### Interruption Wi-Fi individuelle · fenêtre séparée

L’opérateur confirme le blocage puis le déblocage individuel par MAC, sans horodatage fourni. Surveillance pendant 204,747 s entre les premiers et derniers départs. Une requête capteurs puis une requête de statut par tour, statut omis si les capteurs ne répondent pas. Les échecs restent dans les dénominateurs. Les quantiles de latence portent sur les succès.

| Route | Succès / essais | P50 (ms) | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| `/api/sensors` | 170 / 187 | 229,74 | 549,22 | 707,61 | 1 903,52 |
| `/api/status` | 170 / 170 | 71,11 | 248,33 | 601,53 | 668,00 |

- Une expiration isolée à +82,029 s, suivie d’une réponse sans changement du compteur de reconnexions. Cause indéterminée.
- Dernière réponse capteurs avant la série d’échecs à +139,481 s. Seize expirations consécutives, délai configuré à 2 s. Première réponse capteurs reçue à +174,379 s. Écart de 34,898 s entre réceptions. Le délai propre de reconnexion après déblocage ne peut pas être isolé.
- Compteur de reconnexions passé de 0 à 1. Identifiant de démarrage inchangé. Temps de fonctionnement encadrant la coupure de 1 221 893 à 1 256 782 ms. Les séquences ont progressé de 697 pour la distance, 18 pour le bouton et 21 pour le PIR. Les lectures intermédiaires ne sont pas connues. Trente-deux réponses de statut avec compteur à 1, aucun nouvel échec pendant les 30 s de surveillance après reprise.
- Tas libre de 209 228 à 209 728 octets. Quatre réponses de distance invalides et masquées (deux statuts 4, un 7 et un 12). Aucune entrée périmée observée. La scène n’est pas contrôlée pendant cet essai. Les 17 expirations sont comptabilisées séparément des mesures à connexion nominale.

### Série à la règle · trois positions approximatives

L’opérateur indique environ 27 cm au maximum, puis 20 cm après correction de la position de la cible, puis 10 cm. Il confirme avoir déplacé la cible pendant l’essai intermédiaire. Les fenêtres sont sélectionnées a posteriori d’après les paliers et la chronologie déclarée. Les bornes de début sont incluses et les bornes de fin exclues. Aucune synchronisation externe ne date les gestes à la seconde.

Sur 240,007 s, 368/368 réponses conformes de `/api/sensors`. Latences de 237,55 ms à la médiane, 576,98 ms au P95, 792,96 ms au P99 et 997,20 ms au maximum. Sur 124 publications distinctes de distance, 122 sont valides. Deux lectures invalides avec valeur nulle sont conservées dans le bilan, à +70,771 s (statut 4) et +162,374 s (statut 12). Âge maximal de la distance 2 016 ms. Aucun redémarrage détecté ni valeur périmée observée.

| Fenêtre (s) | Position déclarée | Réponses | Publications distinctes valides | Min / médiane / max (mm) | Écart type (mm) | Médiane moins repère (mm) |
|---|---|---:|---:|---|---:|---:|
| 0 à 50 | ≈ 270 mm | 77 | 26 | 281 / 301,5 / 320 | 16,86 | +31,5 |
| 75 à 105 | Avant correction, position inconnue | 46 | 15 | 234 / 239 / 241 | 2,68 | — |
| 120 à 140 | ≈ 200 mm, après correction | 30 | 10 | 212 / 214 / 216 | 1,18 | +14 |
| 170 à la fin | ≈ 100 mm | 108 | 35 | 99 / 100 / 101 | 0,47 | 0 |

Le palier à 239 mm précède le repositionnement confirmé. Il est exclu du calcul à 200 mm. L’écart entre les deux paliers intermédiaires ne mesure donc pas une dérive du télémètre. Les intervalles de mouvement et d’attente hors tableau sont inclus dans le bilan global. Les écarts types descriptifs utilisent les publications distinctes avec diviseur N. Les écarts aux repères sont indicatifs, l’incertitude de la règle et du positionnement reste inconnue.

**Alternance à surveiller.** Au repère de 270 mm, les 26 publications sont toutes valides au statut 0. La séquence progresse de 41 à chacun des 25 intervalles. Les 13 séquences paires vont de 281 à 287 mm (médiane 284), les 13 impaires de 316 à 320 mm (médiane 318). La médiane globale tombe entre ces deux groupes. Après correction à 200 mm les médianes par parité sont de 213 et 215 mm, puis de 100 et 100 mm à 100 mm. La corrélation constatée dans les publications n’établit pas le comportement de chaque acquisition interne. À reproduire avec cible fixe, géométrie contrôlée et journalisation locale des acquisitions avant tout ajustement. Aucune compensation ajoutée.

## M092-E · 14 et 15 décembre 2026 · P25 et diagnostic du bouton

### Traçabilité de l’installation de référence

Départ sur la branche firmware au SHA `72b2016362246389a053a9797be1b8424429ce6b`, confirmé en local et à distance. Le 14 décembre, l’opérateur a confirmé XSHUT initialement sur GPIO16 puis son déplacement hors tension vers P25. Version commerciale de la carte et budget du régulateur inconnus. Le [plan](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) sépare alimentation du Grove et alimentation de la carte. La [variante portable](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md) est une option de construction.

- Le premier lancement de qualification Windows PowerShell a échoué avant les tests par défaut de résolution du chemin. Résolution déplacée dans le corps des lanceurs. Les contrôles finaux ont réussi sans chemin de firmware explicite.
- Avant diagnostic, 453/453 vérifications natives sur chacun des profils série GPIO16 et portable P25, dont des contrôles communs. Les 18 tests synthétiques du collecteur ont réussi. L’affectation de XSHUT à GPIO4 a été rejetée par le compilateur.
- Première image P25 portable, programme 1 091 184 / 1 310 720 octets, globales 61 876 / 327 680, binaire 1 091 344 octets. Profil actif avec Wi-Fi privé, XSHUT 25 et test Volume +. Premier lancement du transfert arrêté avant écriture par la vérification d’identité qui visait encore l’ancien dossier. Chemin corrigé, identité et image recontrôlées.
- Même ESP32-D0WD-V3 révision 3.1, 4 Mo, COM6. Écriture de la seule application à partir de `0x10000` à 115 200 bauds, 89 blocs vérifiés. Comparaison intégrale indépendante du binaire par `esptool verify-flash` terminée avec code 0. Un reset ROM, messages classique, dev.2, GPIO25 et profil portable observés.
- Au redémarrage, sans Grove IR, sur 79,021 s, 287 succès sur 288 requêtes, neuf routes. Une expiration sur `/api/status`. Les 32 distances étaient valides. Bouton au repos sur 32 réponses, PIR indisponible sur 17 puis valide sur 15, première publication à 60 259 ms. Aucun envoi local ni réarmement observé.
- À la reprise du 15 décembre, avant instrumentation, les 99 entrées sources du worktree correspondaient aux copies de compilation. En-tête privé, options et table de partitions concordants. Deux copies binaires identiques, SHA-256 local, somme de contrôle et empreinte interne vérifiés. Cette comparaison utilise les preuves de flash précédentes. Aucune nouvelle lecture de flash à cette étape.

### Incident du bouton

L’opérateur signale un test électrique indépendant du bouton avec une LED et une émission visible du Grove avec une caméra de téléphone. Il rapporte aussi un bouton disponible et valide, à zéro malgré les appuis, avec séquences 52 à 65, et un IR désarmé, sans défaut, soumission ni fin locale. Ces observations indépendantes ne prouvent ni le niveau reçu sur GPIO5, ni le décodage de la trame par le LG.

Comparaison avec M091.3 (`ab4eabcc415463712a535b5a8d082f0da93ead01`) avant ajout des compteurs. Les fichiers du gestionnaire de bouton sont identiques, de même que GPIO5, l’entrée avec rappel interne, la polarité active basse, les 50 ms de filtrage et les 2 000 ms de publication périodique. Aucune autre affectation MILES à GPIO5. La variante portable utilise GPIO4 pour l’IR, 13 pour la LED, 25 pour XSHUT, 22 et 21 pour SDA et SCL, 27 pour le PIR.

La boucle échantillonne le bouton indépendamment des valeurs PIR et distance. L’IR utilise le niveau filtré et exige le Wi-Fi, une lecture disponible, valide et fraîche, et un périphérique RMT prêt sans défaut. Le PIR peut allumer la LED même si le bouton est au repos. Les acquisitions et HTTP partagent la boucle, un retard peut espacer les lectures. Le mode portable ignore la console série et ne propose aucune commande HTTP.

**Reproduction sur doubles** — un niveau haut inchangé suffit à produire les séquences 52 à 65 au repos. Une impulsion courte génère deux fronts bruts sans appui filtré. Un appui puis un relâchement entre interrogations peuvent laisser deux réponses à zéro. Ces scénarios expliquent les limites de l’observation initiale. Ils ne désignent pas à eux seuls la cause sur la carte.

Le diagnostic expose les échantillons de la boucle, les fronts bruts, les transitions filtrées et le plus grand intervalle de lecture. Aucun changement de polarité, de temporisation ou de déclenchement consécutif au signalement. Le premier test d’intégration ajoutant la télémétrie attendait 62 111 ms au lieu de 62 121 ms. Le double d’horloge avance de 10 ms entre la requête précédente et celle de télémétrie. L’assertion corrigée vérifie aussi l’égalité avec le temps de fonctionnement de cette réponse.

### Campagnes du diagnostic · 15 décembre

| Banc | Série GPIO16 | Portable GPIO25 |
|---|---:|---:|
| JSON et spécification | 16 + 17 | 16 + 17 |
| Bouton | 19 | 19 |
| Gestionnaire VL53 et pilote | 44 + 42 | 44 + 42 |
| Transport et transport étendu | 34 + 74 | 34 + 74 |
| HTTP | 157 | 157 |
| Périphériques | 38 | 38 |
| Intégration du sketch | 25 | 25 |
| **Total natif** | **466/466** | **466/466** |

Les profils partagent des tests. Le collecteur a réussi 19/19 tests synthétiques. Le rejeu hors ligne a réussi pour chaque profil sur les neuf routes et 19 instantanés capteurs, avec vérification distincte des diagnostics et des sorties.

Construction privée propre du profil portable avec `-XshutGpio 25 -VolumeTest`. Programme 1 091 840 / 1 310 720 octets (83 %), globales 61 932 / 327 680 (18 %). Application de 1 092 000 octets. Vérifications réussies sur les 99 entrées sources et la configuration locale, les options actives, les deux partitions, les copies de l’image, sa somme de contrôle et son empreinte interne. La présence du diagnostic dans le fichier a été vérifiée indépendamment du numéro de version.

## M092-F · 15 décembre 2026 · Relevé après recâblage

Départ sur `97d8f072c5518ec1260d9a03b4e5264a6a26dea0` en local et à distance. Le premier relevé utilise la variante portable P25 du 14 décembre. Le diagnostic ajouté dans M092-E est absent de la télémétrie de cette application. COM6 détecté sur le PC, sans ouverture du port. Interrogation directe en Wi-Fi du même ESP32 depuis le collecteur strict, sans commande IR.

- Sur 160,109 s entre départs de requêtes, 1 218/1 218 réponses conformes. 374 réponses capteurs, 374 diagnostics de sortie et 374 télémétries, plus 16 requêtes sur chacune des six autres routes. Aucun changement de démarrage détecté. Les 374 mesures de distance lues sont valides.
- Bouton à zéro sur 374 réponses. Les 80 publications distinctes couvrent toutes les séquences 21 à 100. Intervalles de 2 000 à 2 025 ms, médiane 2 010 ms. La continuité des séquences et l’absence de niveau appuyé excluent une publication intermédiaire manquée dans cet intervalle. Une impulsion brute trop courte ou absente reste possible.
- PIR indisponible sur 41 lectures puis valide sur 333, dont 164 à 1 et 169 à 0. Le firmware commande la LED allumée sur 167 diagnostics et éteinte sur 207. Sur les diagnostics immédiatement encadrés par deux lectures identiques et valides des entrées binaires, 149 commandes actives pendant une détection et 155 commandes inactives au repos. Les requêtes successives ne sont pas simultanées.
- L’opérateur ne voit aucune réaction de la LED au mouvement ni au bouton. Le niveau commandé ne prouve ni la tension sur P13 ni le courant dans la diode. La masse commune, les contacts de la plaque, la polarité et les liaisons sont des pistes à contrôler hors tension. Aucune panne matérielle précise établie par ces seules observations.
- IR désarmé sur tous les diagnostics, zéro soumission et zéro fin locale, sans défaut signalé. Aucun test de réception LG pendant cette fenêtre.

### LED raccordée à P13

L’opérateur a identifié le fil de LED sur P15 au lieu de P13 puis confirmé la correction. La reprise de l’allumage au mouvement confirme le retour de la fonction témoin avec le PIR. Le temps de fonctionnement au début de la deuxième fenêtre était de 386 262 ms. Cette trace ne démontre pas de cycle d’alimentation entre les deux séries.

- Deuxième série de 165,234 s, 1 329/1 329 requêtes conformes sur neuf routes. Aucune réinitialisation détectée dans la fenêtre. Distance valide sur 408/409 réponses, une lecture masquée de statut 7.
- Le bouton reste à zéro dans les 409 réponses, sur les 83 publications distinctes de séquence 193 à 275 sans lacune. Intervalles de 2 000 à 2 025 ms, médiane 2 009 ms. L’opérateur indique que la LED réagit au mouvement et ne réagit pas au bouton. Le nombre exact d’appuis réalisés n’est pas confirmé.
- PIR actif sur 218 réponses et au repos sur 191. LED commandée active 221 fois sur 409 diagnostics. Les 371 diagnostics encadrés par deux lectures binaires identiques concordent (201 allumages, 170 extinctions). Le PIR peut masquer un geste sur le témoin. En revanche, la lecture indépendante du bouton reste à zéro. Aucun envoi IR enregistré.

Le mauvais raccordement initial du témoin explique l’absence de réaction visible au PIR. Il ne suffit pas à expliquer le défaut du bouton.

### Remplacement des câbles du bouton

L’opérateur signale le remplacement des fils et confirme avoir appuyé pendant cette capture, sans réaction visible. Le branchement direct sans rail n’a pas été confirmé séparément. Temps de fonctionnement à la première lecture de 686 833 ms. Sur 130,454 s, 1 041/1 041 requêtes conformes. Les 321 réponses capteurs présentent une distance valide et un bouton à zéro. Les 66 publications de bouton, de 342 à 407, sont consécutives. Intervalles de 2 000 à 2 023 ms, médiane 2 012 ms. Aucun appui filtré publié, aucune commande IR soumise.

### Installation du diagnostic après autorisation

L’opérateur a autorisé le téléversement du diagnostic P25 et signalé le mode BOOT prêt. Recontrôle des 99 entrées sources, du profil portable, de la table des partitions, des empreintes et du marqueur de diagnostic de l’image de 1 092 000 octets. Même ESP32-D0WD-V3 révision 3.1 avec 4 Mo sur COM6. Aucun changement de programme depuis le commit de référence.

Transfert à 115 200 bauds de la seule application à partir de `0x10000`. Premier échec à `0x22000` récupéré à la seconde tentative. Arrêts après 7 puis 14 blocs. Le diagnostic direct ROM avec le chargeur déjà actif a renvoyé une erreur de longueur de données lors de la configuration SPI. L’identification par le chargeur actif a confirmé la puce et la flash. Le flux série s’est interrompu à `0x3a000`. Regroupement par quatre pour réduire les reconnexions, puis interruption à `0xfa000` après 78 blocs. Reprise avec saut des blocs déjà conformes et contrôle des 89 blocs. Cause des interruptions série non établie.

Comparaison indépendante de toute l’image par `esptool verify-flash` terminée avec code 0. Un reset ROM et les bandeaux classique, dev.2, GPIO25 et portable ont été observés. Retour Wi-Fi avec `button_diag`, GPIO5, XSHUT 25 et mode portable confirmé.

### Diagnostic actif avec gestes confirmés

Le relevé direct en Wi-Fi dure 180,475 s entre les départs de la première et de la dernière requête. L’opérateur confirme avoir réalisé la série demandée de trois appuis de deux secondes, sans réaction visible du témoin au bouton.

| Contrôle | Observation |
|---|---|
| HTTP | 1 434/1 434 réponses conformes, neuf routes. Aucun changement de démarrage détecté |
| Échantillonnage interne | 1 081 lectures au premier diagnostic et 10 664 au dernier, soit 9 583 lectures supplémentaires. Intervalle maximal depuis le démarrage de 112 ms |
| GPIO5 | Niveau haut, zéro front brut, zéro appui et zéro relâchement filtrés. État stable 0 |
| Bouton HTTP | 442 lectures, 91 publications distinctes, séquences 10 à 100 sans lacune, médiane des intervalles 2 008 ms |
| PIR | 102 lectures de stabilisation, puis 217 actives et 123 au repos |
| LED | 216 commandes actives et 226 inactives. 309 diagnostics encadrés par deux états binaires valides identiques, tous concordants |
| Distance | 434 lectures valides et 8 invalides masquées. Six statuts 7 et deux sans statut natif exposé |
| IR | Zéro soumission, aucune fin locale, aucun armement ni défaut observé |

**Conclusion** — aucun niveau bas n’a été échantillonné pendant cette campagne. La cadence observée suffit pour détecter un niveau bas continu de deux secondes. L’anti-rebond et la fréquence de consultation HTTP ne peuvent expliquer l’absence de fronts bruts. Le défaut se situe au niveau de la lecture de GPIO5 ou en amont. L’observation ne permet pas de choisir entre liaison, contact, masse, erreur de broche ou entrée défaillante. Sans appui détecté, le geste Volume + ne peut pas être armé.

## M092-G · 15 décembre 2026 · Comparaison des entrées P5 et P26

Référence de départ locale et distante `f4b82e28766c58cf063574fc5c60dfaba46875f3`. L’opérateur a confirmé P26 libre et autorisé le téléversement après contrôles. Le but est de changer uniquement la broche d’entrée du bouton, en conservant le même contact, le même retour à la masse, le rappel interne, la polarité active basse et le filtrage de 50 ms. Le profil de comparaison utilise toujours XSHUT sur P25 et le mode local Volume +. La valeur par défaut reste GPIO5.

### Hors carte

| Profil | Vérifications natives | Rejeu strict |
|---|---:|---|
| Bouton 26, XSHUT 25, mode portable | 466/466 | Neuf routes et 19 instantanés |
| Bouton 5, XSHUT 16, mode série par défaut | 466/466 | Neuf routes et 19 instantanés |

Les deux bancs partagent les mêmes assertions. Le test du bouton vérifie la broche réellement configurée et lue avec le double Arduino. L’intégration compare la réponse de télémétrie au profil demandé. Les 19 tests synthétiques du collecteur ont réussi. Le premier contrôle négatif lancé en ligne de commande n’a pas confirmé le message attendu. Après vérification des arguments du compilateur et du texte d’erreur, les trois essais avec 4, 25 ou 27 comme entrée du bouton sur le profil XSHUT 25 sont rejetés par les assertions de sélection et d’unicité.

Compilation propre privée ESP32 classique avec `-ButtonGpio 26 -XshutGpio 25 -VolumeTest`. Programme de 1 091 848 / 1 310 720 octets (83 %), globales de 61 932 / 327 680 (18 %). Application de 1 092 000 octets. Les 99 fichiers sources, l’en-tête local et les options de construction correspondent. Table des partitions inchangée. Comparaison des copies, de l’empreinte SHA-256 locale, de la somme de contrôle et du hachage interne réussie. L’image est de même taille que le diagnostic P5 mais les 89 blocs comparés diffèrent.

### État du banc

COM6 est visible. Le déplacement du fil vers P26 et le mode de programmation restent à confirmer. Aucune écriture P26 à ce stade. Le test électrique indépendant du bouton et la lumière infrarouge observée à la caméra par l’opérateur ne prouvent ni le passage à zéro de l’entrée de la carte ni le décodage par le téléviseur. Pour comparer les entrées, contrôler la broche annoncée, les fronts bruts et les compteurs d’appuis et de relâchements pendant trois cycles courts avant le test IR.

## M092-H · 15 décembre 2026 · Installation du profil P26

Source et référence distante vérifiées `700b0127ef9dc4d3507f1fb63077a82dbc3f6387`. Montage P26 et mode de programmation déclarés prêts. Même ESP32-D0WD-V3 révision 3.1, flash 4 Mo. Concordance de l’identité privée sur COM6, des 99 entrées sources, de l’en-tête privé, des options et du partitionnement. Empreinte SHA-256 locale, somme et hachage interne de l’image contrôlés. Réutilisation de la compilation et des campagnes M092-G.

Écriture de l’application seule à partir de `0x10000`. Interruptions après 16, 32 et 36 blocs. Échec de synchronisation à 57 600 bauds. Les lots réduits ont permis de progresser de 32 à 36 sans éliminer les erreurs. Une identification incomplète de la mémoire a suspendu l’écriture. Reprise avec contrôles d’identité et exclusion des blocs déjà conformes. Cause des pertes série indéterminée.

À 115 200 bauds, 89/89 blocs acceptés. Vérification indépendante `verify-flash` sur les 1 092 000 octets, code retour 0. Une ligne de reset au redémarrage demandé. Bannières ESP32 classique, 0.1.0-dev.2, GPIO26 INPUT_PULLUP, XSHUT GPIO25 et mode portable Volume + observées. Confirmation par HTTP de l’identité, du bouton 26, de XSHUT 25 et du mode portable.

### Capture HTTP stricte de 180,457 secondes

1 380 requêtes réussies sur neuf routes. 424 passages sur chacune des routes capteurs, actionneurs et télémétrie, 18 sur chacune des six autres. Aucun redémarrage détecté, compteur de reconnexions à zéro. Latences capteurs en ms, médiane 153,08, p95 300,43, p99 440,52, maximum 686,76.

- Bouton P26 haut, 1 047 à 10 568 lectures cumulées, écart maximal 112 ms. Zéro front brut, appui ou relâchement détecté. 90 publications distinctes valides de séquence 10 à 99 à la valeur 0, période médiane 2 008 ms. Appuis non confirmés sur cette fenêtre.
- PIR indisponible sur 100 lectures initiales puis 324 lectures valides au repos. LED commandée éteinte sur les 424 observations. Aucune soumission IR.
- Télémètre sans référence mesurée, 143 publications distinctes dont 127 valides entre 1 621 et 1 653 mm, médiane 1 634 mm. Les 16 lectures invalides de statut 7 sont exclues des distances. Aucune conclusion d’exactitude.

## M092-I · 16 décembre 2026 · Recherche du défaut de lecture

Départ vérifié sur la branche firmware au commit `78ebc8329bfc7e37837b5ed226cbbf82958f4fb2`. Même équipement et même profil P26 avec XSHUT P25. Aucun téléversement.

L’opérateur signale que le bouton ne fonctionne toujours pas. Le temps de fonctionnement au début de la nouvelle capture (133 810 ms) est inférieur à celui de fin de la précédente (198 958 ms). Les compteurs ont été réinitialisés entre les deux séries. L’instant des appuis par rapport au redémarrage reste inconnu.

Sur 8,33 s, 69 requêtes réussies sur neuf routes. Les 21 relevés du bouton indiquent 0. Le compteur passe de 7 366 à 7 796 lectures avec un écart maximal de 112 ms, niveau haut, aucun front, aucun appui ou relâchement. Le PIR change trois fois d’état. Dans les 16 cas où deux états identiques du bouton et du PIR encadrent la lecture des actionneurs, la commande LED suit le PIR. Aucune soumission IR.

### Appui contrôlé sur P26

L’opérateur a précisé que le bouton était toujours branché puis a confirmé un appui demandé de deux secondes. Le relevé de 240,5 s contient 729 requêtes réussies, 81 observations du bouton à 0 et une progression de 10 052 à 23 196 lectures brutes. Après confirmation, 39 autres requêtes réussies, durée de fonctionnement déjà à 436 572 ms et compteur final de 24 166 lectures. Le niveau brut reste haut, avec zéro changement, zéro appui et zéro relâchement. L’écart maximal entre deux lectures est de 112 ms.

**FAIL fonctionnel sur le montage testé.** Le comptage des changements bruts précède le filtre de 50 ms dans `ButtonManager::update`. Le filtre ne peut donc pas expliquer à lui seul l’absence de changement brut. Le PIR étant actif sur les 11 observations finales, la commande LED déjà allumée ne permet pas de juger le bouton. Aucune conclusion de panne interne de la carte.

### Bouton seul sur P26

L’opérateur a indiqué ne laisser que le bouton sur P26 et confirmé trois appuis. Aucun essai par résistance seule. L’ESP32 indiquait déjà 645 939 ms de fonctionnement au début de la capture. Le test seul ne documente donc pas un démarrage à froid. Sur les 100 premières secondes, avant la coupure demandée pour remonter les capteurs, 804 requêtes réussies sur les neuf routes. De 37 722 à 46 126 lectures du bouton, six transitions brutes et trois cycles filtrés, état final relâché.

| Cycle | Séquences appui et repos | Appui publié (ms depuis démarrage) | Repos publié (ms) | Durée publiée (ms) |
|---|---|---:|---:|---:|
| 1 | 363 et 364 | 725 348 | 726 312 | 964 |
| 2 | 365 et 366 | 727 433 | 728 944 | 1 511 |
| 3 | 367 et 368 | 730 181 | 731 396 | 1 215 |

**PASS fonctionnel pour trois cycles**, sans validation d’un maintien exact de deux secondes. Les durées viennent des publications du firmware. Aucun rebond supplémentaire observé à la cadence de lecture. Le gestionnaire LED a commandé l’allumage pendant les appuis, sans observation optique sur ce montage. Zéro soumission IR.

Le télémètre est indisponible sur les 248 lectures. Le PIR déclaré débranché produit tout de même 248 lectures marquées valides à zéro. Le gestionnaire lit un niveau numérique après temporisation, sans détection de présence physique. Ce zéro ne prouve aucune absence de mouvement.

La capture a continué après cette fenêtre. 188 autres succès puis 61 délais dépassés consécutifs à partir de 122,94 s après la demande de mise hors tension. Total brut de 992 succès sur 1 053 requêtes. La série inclut le changement de montage prévu et ne constitue pas un essai de stabilité.

## M092-J · 16 décembre 2026 · Remontage sans IR

Branche firmware et référence distante contrôlées au commit `de1767d2393fa5f6e11b96cdce43a0ba228808ff`. L’opérateur a confirmé le remontage sans IR. Aucun téléversement et aucune modification du firmware. La première tentative sur `/api/sensors` a enregistré 21 délais dépassés, COM6 absent. Le relevé suivant a démarré après le retour de COM6. L’identité de la carte et le profil P26, XSHUT P25, mode portable ont été vérifiés en Wi-Fi.

### Lecture simultanée sur 200,31 s

1 587 réponses acceptées par le collecteur strict sur neuf routes. Aucune erreur HTTP pendant cette seconde capture. Durée de fonctionnement observée de 6 086 à 205 979 ms. Aucun redémarrage détecté, compteur de reconnexions à zéro. Aucune soumission IR. Les six autres routes ont été lues 20 fois chacune.

| Route | Requêtes | Médiane (ms) | p95 (ms) | p99 (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|---:|
| /api/sensors | 489 | 151,55 | 323,52 | 422,52 | 988,63 |
| /api/actuators | 489 | 38,25 | 56,82 | 65,24 | 69,39 |
| /api/telemetry | 489 | 39,05 | 58,40 | 65,25 | 319,90 |

- P26 au niveau haut. Le compteur passe de 355 à 10 877 lectures. Écart maximal de 112 ms, aucun changement brut, appui ou relâchement. 101 publications distinctes de séquence 3 à 103 à zéro, période médiane 2 009 ms.
- PIR indisponible sur 132 lectures pendant la mise en route. Première publication à 60 208 ms. Puis 248 observations actives et 109 au repos. Sur les 325 lectures de commande LED encadrées par deux états valides identiques du bouton et du PIR, 230 commandes allumées avec PIR actif et 95 éteintes au repos. Le contrôle porte sur la commande logicielle.
- Télémètre sans cible de référence. Sur 121 publications distinctes, 113 valides de 6 à 1 438 mm et huit invalides, dont sept de statut 7 et une de statut 12. Les valeurs invalides sont exclues des distances. La variation de la scène ne permet pas de déduire une précision.

Contrôle complémentaire de 39 requêtes réussies après la fenêtre principale. Dernier diagnostic à 237 778 ms, 12 592 lectures cumulées, zéro transition. Les gestes demandés et l’observation visuelle de la LED ne sont pas encore confirmés.

## M092-K · 16 décembre 2026 · Comparaison de la lecture brute et des appuis

Base locale et distante vérifiée `f7473b5f90366ba85e9ec822892dc8739d7a46f3`. Recontrôle des 99 entrées sources avec la copie de compilation, du profil portable P26 et XSHUT P25, de l’en-tête privé, des partitions, des empreintes et de l’image locale. Aucune modification du binaire, aucune nouvelle écriture sur la carte.

### Appui physique après remontage, IR débranché

L’opérateur a confirmé un appui demandé de deux secondes. La durée physique n’est pas instrumentée. Avant le geste, 54 réponses HTTP valides et dernier diagnostic à 439 065 ms avec 23 534 lectures. Après confirmation, 39 réponses valides et dernier diagnostic à 533 520 ms avec 28 665 lectures. Sur ces 5 131 lectures supplémentaires, zéro transition brute, zéro appui et zéro relâchement. Le dernier niveau est haut et l’écart maximal entre lectures est de 112 ms. Le PIR et le télémètre produisent des données.

**FAIL pour cet appui.** Le comptage des changements bruts précède l’anti-rebond. Le PIR peut maintenir la commande de LED active mais il n’intervient pas dans la lecture de P26. Le compteur reflète le résultat de digitalRead, sans mesure électrique indépendante.

La comparaison de l’heure de création des journaux avec la durée de fonctionnement de la carte donne des instants de démarrage estimés à moins de 0,1 s d’écart entre l’échec initial et le succès bouton seul en M092-I. Cela concorde avec un même démarrage, sans en constituer une preuve absolue. La capture M092-J et les deux nouveaux relevés concordent avec un second démarrage à moins de 0,4 s près. L’initialisation seule n’explique donc pas aisément la différence.

### Essais logiciels sur PC

L’ancien double Arduino du test d’intégration associait au bouton toute entrée autre que P27 et ignorait les modes. Le banc unitaire du bouton contrôlait déjà la broche. Le double d’intégration vérifie désormais la sélection et le rappel interne, et rejette une écriture hors sortie. Un second démarrage simulé exerce trois cycles sur la boucle réelle du sketch, PIR bas puis haut, puis perte I²C avec changement de mouvement. Six changements bruts, trois appuis, trois relâchements, niveaux HTTP conformes et aucune soumission IR simulée.

- P26, XSHUT P25, portable et profil par défaut P5, XSHUT P16, série. 473/473 contrôles natifs pour chacun, dont 32 en intégration. Les sept contrôles supplémentaires comptent les six réponses et vérifient chaque état. Les profils partagent les mêmes assertions.
- Deux rejeux stricts sur neuf routes et 19 instantanés initiaux chacun. 19/19 tests du collecteur. Avertissement de comparaison d’entiers signés et non signés dans json_helpers.cpp, sans changement de ce code.
- Les signaux, le réseau, le cœur ST et le temps sont simulés. Le pas de 50 ms ne reproduit ni les tensions, ni l’intégralité du pilote ESP32, ni les délais réels de la carte. Le défaut ne s’est pas reproduit dans ces conditions.

Contrôle négatif local sur le double utilisé avec P26. Lecture sur P5, changement du mode de P26 en sortie et écriture sur cette entrée rejetés tous les trois. Relevé matériel ultérieur de 39 requêtes réussies avant isolement du télémètre, compteur de 42 251 lectures sans transition. La série comparative sans télémètre reste en attente.

## M092-L · 16 décembre 2026 · Essai sans télémètre

Base locale et distante vérifiée `4e1afad2f150c5de31bbe6b1491bd8b13e19cec5`. Même profil bouton P26, XSHUT P25, mode portable. Aucun changement de programme, aucune écriture sur la carte. Télémètre retiré selon l’opérateur, IR débranché.

### Bouton, LED et PIR

**FAIL pour les trois appuis confirmés.** L’opérateur n’a observé aucun changement de LED pendant les appuis. Durées demandées de deux secondes, sans mesure indépendante. Le diagnostic P26 rapporte 1 526 lectures au début et 16 823 à la fin, soit 15 297 lectures supplémentaires. Niveau haut, zéro transition brute, zéro appui et zéro relâchement. Les 91 publications distinctes du bouton sont restées à zéro. L’intervalle maximal entre lectures du bouton depuis le démarrage est de 23 ms sur ce test contre 112 ms au relevé M092-K.

| Observation | Résultat |
|---|---|
| Collecteur HTTP strict | 1 425 réponses acceptées en 180,6 s sur neuf routes |
| Temps de fonctionnement | 17 756 à 198 134 ms, aucun redémarrage détecté |
| Télémètre | 439 lectures indisponibles, aucune distance numérique |
| PIR | 104 lectures de mise en route, puis 245 actives et 90 au repos |
| LED | 244 commandes allumées et 195 éteintes sur la capture entière |
| IR | Zéro soumission, aucune réception TV évaluée |

Sur les 303 lectures de commande LED encadrées par deux relevés stables et valides du PIR et du bouton, 225 commandes allumées correspondent au PIR actif et 78 commandes éteintes au repos. Les requêtes étant successives, la commande peut changer entre deux lectures. Ce relevé logiciel ne prouve pas l’allumage physique.

Le défaut se produit sans acquisition de distance. Le gestionnaire du télémètre reste compilé et réessaie de joindre le capteur absent. L’essai exclut la nécessité de mesures actives du télémètre pour reproduire le défaut. Il ne prouve pas une défaillance du PIR, du bouton, du câblage ou du firmware.

Un complément de 39 requêtes réussies sur le même démarrage confirme un compteur de 19 407 lectures sans changement brut. Le retrait du PIR reste à confirmer.

## M092-M · 16 décembre 2026 · Comparaison du bouton avec et sans LED

Base locale et distante vérifiée `1055e39940cbd4db274a1485a32527987dc997bf`. Profil P26 avec XSHUT P25. Aucune modification du firmware ni nouvelle écriture sur la carte.

### Montage annoncé avec bouton et LED

**FAIL pour les trois appuis confirmés.** L’opérateur n’a observé aucune réaction de la LED. La commande logicielle est restée éteinte sur les 444 relevés. P26 au niveau haut, compteur de 33 147 à 48 384 lectures, soit 15 237 supplémentaires. Zéro transition brute, zéro appui et zéro relâchement. Intervalle maximal depuis le démarrage de 23 ms. Les 91 publications distinctes du bouton sont restées à zéro.

En 180,4 secondes, 1 440 réponses HTTP acceptées sur les neuf routes. Aucune reconnexion ni soumission IR détectée. Télémètre indisponible sur les 444 lectures. L’entrée du PIR est restée à zéro. Le retrait du PIR avait été demandé, sans confirmation distincte de son état physique pendant cette série. Un niveau bas ne suffit pas à prouver son absence.

Le temps de fonctionnement passe de 390 315 à 570 379 ms pendant cette capture. L’instant de démarrage estimé concorde à moins de 0,2 s avec celui de M092-L. La capture suivante commence à 588 661 ms, sans indice de redémarrage entre les deux. La comparaison porte sur les montages annoncés, sans validation de deux démarrages à froid.

### Retour annoncé au bouton seul

1 131 requêtes réussies sur les neuf routes en 140,5 secondes. Le compteur passe de 49 939 à 61 822 lectures. Sur 349 observations, 71 publications distinctes du bouton à zéro. Un complément de 39 requêtes réussies donne 67 918 lectures cumulées à 800 802 ms. Aucun front, appui ou relâchement détecté. L’opérateur a confirmé la préparation du montage. Les gestes pour cette seconde série restent à confirmer. Ce relevé ne peut donc pas être classé comme un échec d’appui. Aucune émission IR demandée.

## M092-N · Mesures du 16 décembre 2026 et reprise du 17 décembre

Référence de départ locale et distante vérifiée `91435ce8495d14d9e03e34a1219a1df66d5cfa36`. Profil P26 avec XSHUT P25. Relecture des captures conservées. Aucune nouvelle écriture sur la carte.

### Bouton seul, fin de M092-M

**FAIL sur les trois appuis confirmés après la première publication.** De 49 939 à 79 986 lectures cumulées, soit 30 047 lectures supplémentaires sans transition brute, appui ni relâchement. L’écart maximal entre deux lectures est de 23 ms. Aucun indice de remise à zéro. Le dernier contrôle comprend 54 réponses acceptées, dont 16 relevés du bouton à zéro. Les instants de démarrage estimés à partir des trois journaux concordent à moins de 0,2 s près.

### Résistance seule, puis bouton maintenu au démarrage

Le test déclaré avec 220 Ω entre P26 et GND donne 39 réponses valides dont 11 lectures du bouton à 1. Niveau brut bas, commande LED active. Trois transitions cumulées ont eu lieu entre les captures. La carte ne montre pas de remise sous tension pour cet essai. La détection du niveau bas est établie, sans mesure électrique indépendante. L’essai distinct avec la résistance au bout des deux fils du bouton s’est révélé irréalisable, il n’a pas été effectué.

Après déconnexion USB vérifiée puis retour de COM6, bouton maintenu au démarrage selon l’opérateur. Deux captures se chevauchent sur le même démarrage (105 et 345 requêtes acceptées). De 8 à 51 s, le niveau est bas, l’état publié vaut 1, aucun changement brut. À 66 s, un relâchement est enregistré, sans appui compté car le bouton était maintenu dès l’initialisation. Les 11 lectures du contrôle suivant donnent 0. **PASS pour le maintien et le relâchement.**

Sur ce démarrage, 1 038 requêtes réussies avant trois appuis confirmés, puis 39 requêtes de contrôle. Entre les diagnostics à 208 130 et 253 637 ms, les compteurs passent de 1 à 7 transitions, de 0 à 3 appuis et de 1 à 4 relâchements. **PASS pour le comptage des trois cycles.** Ils ont eu lieu entre les captures. Leur durée individuelle reste inconnue.

### Redémarrage demandé avec bouton relâché

**FAIL pour le décompte exact.** Trois gestes annoncés, quatre appuis et quatre relâchements comptés. Les deux premiers états appuyés publiés durent 936 et 951 ms.

| Temps depuis démarrage (ms) | Source | Observation lors du troisième geste |
|---:|---|---|
| 38 801 | Capteurs | Séquence 23, état appuyé |
| 39 688 | Diagnostic | Cinq transitions, trois appuis et deux relâchements |
| 39 897 | Capteurs | Séquence 25, état appuyé à nouveau |
| 40 158 | Capteurs | Séquence 26, état relâché |
| 40 168 | Diagnostic | Huit transitions, quatre appuis et quatre relâchements |

La séquence 24 n’a pas été lue. Le dernier état appuyé publié dure 261 ms. Les transitions brutes précèdent le filtre de 50 ms. Les journaux ne permettent pas d’établir l’origine électrique du cycle supplémentaire. Aucun ajustement du filtre.

**PASS pour le geste de contrôle isolé.** Un seul appui supplémentaire confirmé, publication à 119 955 ms, repos à 122 553 ms. Durée publiée de 2 598 ms. Les compteurs passent de huit à dix transitions, de quatre à cinq cycles. La capture de 210,4 s qui inclut le redémarrage volontaire et ce contrôle totalise 1 636 succès sur 1 638 requêtes. Les deux délais dépassés sur les capteurs puis les actionneurs coïncident avec le redémarrage. Aucune soumission IR.

### 17 décembre · Bouton seul après mise sous tension

Montage confirmé par l’opérateur. **PASS pour les trois gestes annoncés.** Les compteurs partent de zéro et atteignent six transitions brutes, trois appuis et trois relâchements. Les durées ci-dessous mesurent les états publiés, sans mesure mécanique indépendante.

| Cycle | Séquences | Appui (ms depuis démarrage) | Repos (ms) | Durée (ms) |
|---|---|---:|---:|---:|
| 1 | 51 et 52 | 100 336 | 101 204 | 868 |
| 2 | 53 et 54 | 103 116 | 104 015 | 899 |
| 3 | 55 et 56 | 106 038 | 107 109 | 1 071 |

La commande logicielle de LED est active sur six observations. L’opérateur n’a observé aucun allumage et indique que seul le bouton est branché. Le télémètre est indisponible sur les 347 relevés, avec erreur `sensor_absent` vérifiée séparément. P27 à zéro après la garde initiale ne qualifie pas le PIR absent.

Le maximum cumulé entre lectures du bouton passe de 22 à 514 ms entre deux diagnostics qui encadrent une requête `/api/echo` de 538,69 ms. Le traitement HTTP et la lecture du bouton partagent la boucle principale. La coïncidence temporelle ne prouve pas la cause du délai. Un appui plus court que cet intervalle peut passer inaperçu. Aucun des trois gestes annoncés n’a été perdu ici.

Les journaux contiennent 1 123 réponses acceptées sur les neuf routes puis 56 délais dépassés pendant la coupure destinée au remontage (1 179 requêtes au total). COM6 a disparu. Aucune soumission IR.

## M092-O · 17 décembre 2026 · LED indépendante du PIR

Référence locale et distante initiale `2bfbbea201abc30162374a1f3c38c73c94e803b3`, ESP32 classique, bouton P26, XSHUT P25, profil portable. IR débranché.

### Montage réassemblé avant modification

L’opérateur a confirmé le montage et observé une réaction de la LED. La demande portait sur trois appuis. Les compteurs ont enregistré quatre cycles, huit changements bruts et un retour au repos. Faute de décompte physique explicite, le quatrième cycle ne peut pas être classé comme un double comptage certain.

| Cycle | Appui publié (ms) | Relâchement (ms) | Durée publiée (ms) |
|---|---:|---:|---:|
| 1 | 65 209 | 65 698 | 489 |
| 2 | 66 692 | 67 322 | 630 |
| 3 | 78 735 | 79 187 | 452 |
| 4 | 79 918 | 80 802 | 884 |

Les 2 091 requêtes en 260,2 secondes ont passé les contrôles stricts sur neuf routes. Aucun redémarrage détecté, aucune soumission IR. Intervalle maximal entre lectures du bouton de 112 ms. Première publication du PIR après 60 256 ms, puis alternance des deux niveaux. La LED a été commandée allumée lors de mouvements sans appui. Télémètre actif sur 645 lectures et 131 publications distinctes, toutes de statut 0, de 4 à 32 mm, médiane 11 mm. Cette scène sans distance de référence ne valide pas l’exactitude.

### Changement et essais sur PC

À la demande de l’opérateur, suppression de l’entrée mouvement de `LedManager::update`. Le sketch continue à transmettre les relevés du PIR au serveur HTTP. L’appui, la transmission IR en cours et le clignotement hors connexion sont conservés. Le code de lecture du bouton et l’anti-rebond restent inchangés.

Le banc d’intégration vérifie l’indépendance de la sortie LED avec le PIR haut, y compris au terme d’une émission simulée, et la publication du mouvement. Le test du gestionnaire contrôle l’extinction au relâchement. Le profil P26 avec XSHUT P25 portable et le profil P5 avec XSHUT P16 série réussissent chacun 474 contrôles natifs. Il s’agit des mêmes assertions sur deux profils. Deux rejeux des neuf routes et des 19 instantanés initiaux ont réussi. Les 19 tests synthétiques du collecteur passent.

### Compilation privée et transfert

Compilation propre avec `-ButtonGpio 26 -XshutGpio 25 -VolumeTest`. Programme de 1 091 836 octets sur 1 310 720 (83 %), globales de 61 932 sur 327 680 (18 %). Application de 1 092 000 octets. Vérifications réussies sur les 99 entrées sources, le fichier privé local, les options, la table de partitions, la copie du binaire, la somme et le hachage de l’image. Aucun binaire ni identifiant réseau publié.

Après autorisation explicite, identification du même ESP32-D0WD-V3 révision 3.1 avec flash de 4 Mo. Transfert de l’application seule à partir de `0x10000`, par lots avec reprise des blocs conformes à 115 200 bauds. Interruptions série au premier lot et après 16, 20, 24 puis 56 blocs. Les contrôles d’identité qui n’ont pas abouti ont suspendu la reprise. La cause des interruptions n’est pas établie.

Après remise en mode BOOT par l’opérateur, reprise au bloc 57. Nouvelle interruption après 80 blocs et trois lots en échec après 84 blocs. La reprise bloc par bloc a abouti. Au total, neuf échecs de lots conservés au journal local. **89 blocs sur 89 acceptés et vérification indépendante des 1 092 000 octets par `verify-flash` avec code retour 0.** Une seule ligne de reset observée au redémarrage demandé. Démarrage ESP32 classique 0.1.0-dev.2, P26 avec rappel interne, XSHUT P25 et profil portable confirmés sur la liaison série. Wi-Fi rétabli. Aucun changement de câblage requis.

### Vérification physique après installation, émetteur IR débranché

**PASS pour la séparation PIR et LED.** L’opérateur confirme le fonctionnement de la LED. La vérification suivante compare chaque commande HTTP encadrée par deux relevés capteurs identiques pour le bouton et le PIR, après la garde initiale du PIR. Les lectures HTTP sont successives. Ces observations se répètent sur un même mouvement et ne comptent pas des événements physiques indépendants.

| Bouton | Mouvement | LED commandée | Observations après installation |
|---|---|---|---:|
| Relâché | Oui | Éteinte | 250 |
| Relâché | Non | Éteinte | 123 |
| Appuyé | Oui | Allumée | 2 |
| Appuyé | Non | Allumée | 2 |

Avant modification, les 224 observations comparables avec PIR actif et bouton relâché commandaient l’allumage. Après modification, aucune sur 250. La capture montre huit changements bruts et quatre cycles filtrés, avec des durées publiées de 704, 844, 908 et 1 599 ms. Le quatrième appui commence 2 926 ms après la fin du troisième. L’opérateur a confirmé quatre appuis, dont le dernier plus long. **PASS pour les quatre cycles sur cette série.**

1 668 requêtes acceptées sur les neuf routes en 210,69 s. Aucun redémarrage, aucune reconnexion relevée, aucune soumission IR. Sur 514 lectures du télémètre, 105 publications distinctes, valides selon le capteur, de 1 à 9 mm, sans référence de distance. Écart maximal entre échantillons du bouton de 112 ms. Mémoire libre observée de 209 272 à 213 044 octets.

| Route | Requêtes | p50 (ms) | p95 (ms) | p99 (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|---:|
| / | 21 | 42,39 | 51,97 | 57,33 | 57,33 |
| /api/actuators | 514 | 44,04 | 62,60 | 96,71 | 520,47 |
| /api/capabilities | 21 | 45,61 | 56,19 | 62,86 | 62,86 |
| /api/echo | 21 | 43,86 | 65,17 | 67,51 | 67,51 |
| /api/health | 21 | 43,68 | 62,99 | 64,60 | 64,60 |
| /api/ping | 21 | 42,07 | 59,62 | 74,46 | 74,46 |
| /api/sensors | 514 | 170,66 | 289,99 | 309,82 | 454,61 |
| /api/status | 21 | 43,36 | 66,50 | 75,06 | 75,06 |
| /api/telemetry | 514 | 44,25 | 63,83 | 85,33 | 1 428,96 |

Le maximum de télémétrie est une latence de bout en bout. Il ne prouve pas une interruption d’échantillonnage de durée équivalente. Cette courte série ne remplace pas la stabilité avec l’émetteur raccordé.

## M092-P · 17 et 18 décembre 2026 · Émission locale et observation du LG

Base du firmware et du suivi vérifiée sur la branche distante et en local `539713eeddfee41a46f8f1d61b8680f5815b5e43`. Aucun changement du code, du binaire ou des seuils. Collecteur Windows indépendant de M046, validation des réponses avec check_http, contrôle privé de l’identité et du profil, GET uniquement. Durées depuis le début de la capture. Les instants sont ceux des interrogations et ne datent pas précisément les fronts électriques.

### Essai mobile du 17 décembre

Montage déclaré avec bouton P26 et Grove 101020026 sur P4, BreadVolt, sans PIR, LED externe ni SEN0378. Pas de mesure électrique indépendante. Profil portable, démarrage unique observé. La caméra avait montré une lumière lors d’un essai indépendant du module. Elle ne confirme pas la trame de cet essai.

| Début de requête (s) | Armé | Soumissions | Fins locales | Défaut |
|---:|---|---:|---:|---|
| 0,058 | non | 0 | 0 | non |
| 104,574 | oui | 0 | 0 | non |
| 109,165 | non | 1 | 1 | non |

Sur 308 réponses actionneurs, 9 observations armées, 116 avec une fin locale, aucune occupée au moment sondé. Au dernier diagnostic, 36 333 lectures du bouton, 12 fronts bruts, 6 appuis et 6 relâchements filtrés, écart maximal de lecture 62 ms. Le compteur IR reste à 1. Le code construit 34 symboles, octets 04 FB 02 FD, bit faible en premier, porteuse demandée de 38 kHz. Aucune mesure de la fréquence effective, de la puissance, de la visée ou des impulsions. **FAIL fonctionnel sur cet essai**. L’opérateur n’a vu aucune réaction du LG 49LF5400-ZB. Volumes initial et final non chiffrés. Réception indéterminée.

Sur 423,004 s, 1 584 requêtes conformes sur 1 596 (99,25 %). Douze expirations, dont quatre sur sensors, deux sur telemetry, deux sur actuators et une sur chacune de status, ping, health et capabilities. Neuf routes contrôlées. Pic de 2 160,10 ms sur actuators. Sur sensors, médiane 172,05 ms, P95 298,01 ms, P99 516,04 ms, maximum 1 968,89 ms. Plus long intervalle entre débuts de lectures capteurs réussies 12,854 s. Aucun redémarrage détecté, compteur de reconnexion nul. Les 306 réponses capteurs contiennent 149 publications distinctes du bouton. Distance toujours indisponible. Les 170 réponses avec PIR déclaré valide après stabilisation sont exclues des mesures physiques, entrée sans module.

### Préparation du 18 décembre

Deux contrôles sans réponse, quatre puis cinq expirations sur sensors avant confirmation de la mise en service du montage complet. Carte confirmée hors tension à ce moment. Ces contrôles sont distincts de la campagne de stabilité.

### Montage complet du 18 décembre

Mise sous tension confirmée après les deux contrôles carte éteinte. Les dix premières requêtes du lanceur ont aussi expiré avant la première réponse valide, pendant l’attente de mise en service. Elles restent comptabilisées séparément. Temps relatifs au lancement du collecteur. Contrôle de trois routes toutes les 400 ms visées au début, avec les six autres toutes les 10 s, puis neuf routes toutes les 5 s après le geste. Les requêtes sont séquentielles, une expiration retarde les suivantes.

- À +20,119 s, première requête capteurs réussie, uptime 4 145 ms. PIR disponible à +77,490 s. Les trois périphériques d’entrée publient ensemble.
- À +175,188 s, armement. À +177,911 s, une soumission, busy vrai, LED commandée allumée. À +178,387 s, fin locale, busy faux, LED commandée éteinte. Distance valide à 249 mm de part et d’autre, même publication 3217. Le bouton passe de la séquence 84 à 85 et le PIR de 57 à 58. Cela montre la continuité des réponses autour de l’émission sans dater une acquisition optique pendant la trame.
- **Éclair IR vu à la caméra par l’opérateur** sur le banc. Cette observation ne décode ni la porteuse ni le contenu. L’opérateur signale que la LED verte ne fonctionne plus. Les 28 commandes d’allumage observées sur 549 lectures ne prouvent pas l’allumage physique. Vérifier hors tension le trajet P13, la résistance, la polarité et les contacts avant de remplacer un composant. Le résultat positif M092-O reste propre au montage précédent.
- Dernière réponse capteurs du premier démarrage à +300,311 s, uptime 283 091 ms. Sept expirations à partir de +305,206 s. Nouvelle requête capteurs réussie à +319,841 s, uptime 4 204 ms, identifiant de démarrage différent, compteur IR remis à zéro. PIR de nouveau valide à +379,846 s. L’opérateur ne signale aucune intervention à cet instant. **Redémarrage inattendu**. Pas de console série sur batterie ni de motif de redémarrage dans les données HTTP.
- Dernières télémétries de chaque démarrage avant perte de contact, respectivement 15 097 et 29 114 lectures internes du bouton, 60 et 16 fronts bruts, 26 et 7 cycles filtrés, écart maximal 112 ms. Ces cycles ne constituent pas un décompte indépendant des gestes. Les contacts intermittents restent à investiguer.
- À +854,996 s, dernière réponse capteurs avant la seconde coupure, 266 mm valides. À +855,080 s, télémétrie reçue, mémoire libre 209 600 octets. Les expirations reprennent à +855,081 s. La passerelle du PC répondait pendant cette panne, la résolution locale de l’adresse de la carte était incomplète. Ni l’autonomie réelle de la BreadVolt ni la tension sous charge n’ont été mesurées.

### Mesures HTTP du montage complet

Médiane, P95 et P99 au rang supérieur pour les deux centiles, maximum en ms sur les seules réponses conformes. Les pertes figurent séparément.

| Route | Réponses | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| / | 147 | 44,49 | 65,11 | 446,91 | 460,93 |
| /api/actuators | 549 | 43,55 | 63,50 | 75,64 | 503,44 |
| /api/capabilities | 148 | 46,88 | 63,69 | 390,65 | 400,21 |
| /api/echo | 148 | 45,09 | 68,41 | 503,50 | 513,11 |
| /api/health | 147 | 43,81 | 64,78 | 252,15 | 276,87 |
| /api/ping | 147 | 43,80 | 61,83 | 260,45 | 458,40 |
| /api/sensors | 549 | 173,23 | 292,78 | 318,12 | 1 246,85 |
| /api/status | 147 | 44,92 | 65,45 | 434,05 | 532,78 |
| /api/telemetry | 549 | 44,66 | 63,93 | 78,92 | 421,77 |

Sur 549 réponses capteurs, 394 ont les trois valeurs valides. La distance est valide dans 103 réponses avec mouvement et 28 avec bouton pressé. Aucune valeur périmée ni régression de séquence observée au sein d’un démarrage. Aucun constat possible pendant les silences. Déduplication par démarrage, capteur, séquence et instant de mesure.

| Entrée | Réponses valides | Publications observées distinctes | Âge max (ms) | Limites |
|---|---:|---:|---:|---|
| Distance | 545 | 229 dont 225 valides | 2 017 | Quatre invalides de statut 7 masquées. Valeurs valides de 2 à 863 mm, médiane 266 mm, scène non étalonnée |
| Bouton | 549 | 220 | 1 998 | 28 réponses avec appui, pas de comptage physique exhaustif |
| PIR | 398 | 180 | 1 998 | 151 indisponibles pendant les deux démarrages, 107 réponses à 1 |

La mémoire libre observée varie de 207 096 à 213 020 octets sur deux démarrages. Les 147 lectures de statut indiquent zéro reconnexion. Un redémarrage remet les compteurs à zéro. Ces mesures n’excluent pas un incident réseau ou une défaillance d’alimentation.

**FAIL stabilité.** Capture principale de 1 843,566 s. Après les dix expirations initiales, 2 531 réponses conformes sur 3 030 tentatives (83,53 %) en 1 823,447 s. Les 499 expirations se répartissent en 7 lors du redémarrage et 492 sans récupération constatée. Par route, 56 sur la racine, health, status et ping chacune et 55 sur chacune des cinq autres. Une sonde de prolongation distincte chevauchant la fin du test a échoué neuf fois sur sensors et s’est arrêtée sans connexion après 42,006 s. Elle ne prolonge pas la durée de fonctionnement prouvée. Précision de l’opérateur après publication initiale du 18 décembre. Arrêt de la BreadVolt par épuisement de la batterie. L’heure de coupure électrique n’a pas été mesurée. Avant la série finale de 492 expirations, 2 531 requêtes conformes sur 2 538 (99,72 %), dont la période du redémarrage intempestif. Ce sous-ensemble décrit la période précédant la perte durable de contact. Il ne valide pas 30 minutes de fonctionnement. La décharge rapportée explique la coupure finale sans établir la cause du premier redémarrage.

## M092-Q · 18 décembre 2026 · Appui simple, contrôles avant téléversement

Base f0cbfc59ebe03c1a8ed1dcbc851ddfa7b74ee835. Tests natifs de run_qualification.ps1, profils série par défaut, portable à double geste P26/P25 et SinglePress P26/P25. Pour chacun, 481 réussites et zéro échec sur les dix groupes. JSON 16, spécification 17, bouton 19, gestionnaire distance 44, pilote 42, transport 34, étendus 74, HTTP 157, périphériques 46, intégration 32.

Première compilation native interrompue par un objet temporaire manquant à l’édition des liens. Relance avec répertoire temporaire dédié. Le premier scénario d’intégration simulait plus de dix secondes sans lecture avant le geste et déclenchait le rejet de la donnée périmée. Ajout d’une lecture au repos à 59 500 ms dans le scénario. La protection de fraîcheur est conservée et testée séparément.

Sur doubles, contrôle de la trame Volume + 04 FB 02 FD, de trois cycles bouton avec PIR et perte I²C, du maintien, de la reprise après relâchement, des entrées invalides et de l’absence de relance automatique après erreur. Aucune commande série traitée dans ce profil.

Compilation privée ESP32 classique, 1 091 824 octets. Vérification des 99 fichiers sources, de la configuration locale par comparaison sans affichage, des options, des partitions, de l’identité des deux copies du binaire, du marqueur de profil, de la somme de contrôle et du SHA-256 de validation. Ces vérifications hors ligne ne prouvent ni l’écriture sur la carte ni la réception TV.

## M092-R · 18 décembre 2026 · Installation du profil P26 à appui simple

Application privée issue des sources c12343946317b065c42ccec8c408662878ed7911. Accord de téléversement reçu. 99 entrées sources comparées, configuration privée et options vérifiées, partition et empreinte de validation contrôlées. Identité de l’ESP32 classique D0WD-V3 révision 3.1, flash 4 Mo et identifiant privé conformes sur COM6.

### Installation sur USB du PC

Lancement initial du programme de transfert en mémoire vive sans réponse. Nouvelle identification réussie. Journal de transfert avec 15 échecs de lots et 16 départs ou reprises. L’essai à 57 600 bauds a échoué à la connexion. Les changements de câble ont inclus une phase avec voyant allumé et CP210x absent de Windows, suivie du retour sur COM6 en mode normal 0x13. Reprise après intervention BOOT. La cause des interruptions n’est pas attribuée à un seul composant.

Les 89 blocs de l’application à partir de 0x10000 ont été acceptés, avec comparaison des blocs présents. Fin à 115 200 bauds. Vérification indépendante verify-flash sur 1 091 824 octets, code retour 0. Un redémarrage commandé, bandeaux classique, dev.2, P26, XSHUT P25 et profil M092-Q confirmés. Aucune autre partition écrite.

### Bouton sans émetteur

Capture de 145,939 s sur neuf routes. 771 réponses conformes sur 771, aucun changement de démarrage. Sur 187 réponses capteurs, médiane 163,47 ms, P95 281,47 ms, P99 298,87 ms et maximum 369,44 ms. Dernier diagnostic avec 13 797 lectures P26, 12 fronts bruts, 5 appuis et 5 relâchements filtrés, écart maximal 23 ms. Compteurs de soumission et de fin locale de 0 à 5. Aucun défaut RMT observé.

Les trois premiers cycles ont produit successivement les compteurs 1, 2 et 3. Les deux maintiens dépassant quatre secondes n’ont pas provoqué de répétition visible. Le compteur passe ensuite de 3 à 5 entre deux interrogations. L’opérateur a confirmé deux gestes supplémentaires après les trois premiers. Aucun test optique possible sur ce montage.

### Grove 101020026 sur P4 et caméra

Sur BreadVolt, 804 requêtes conformes sur 804 en 152,462 s, sans redémarrage détecté. 14 992 lectures internes du bouton, 12 fronts bruts et cinq cycles filtrés. Les compteurs de soumission et de fin locale passent ensemble de 0 à 1, 2, 3, 4 puis 5 aux interrogations commencées à +57,317, +59,311, +61,487, +63,216 et +65,920 s. Aucun défaut signalé. L’opérateur a vu un éclair par appui à la caméra. Aucune mesure de fréquence ni de contenu de trame par ce procédé.

### LG 49LF5400-ZB sur le profil M092-Q

Avant le déplacement, les compteurs à 5 appartiennent au test caméra. Après changement de démarrage, la première télémétrie à +95,152 s rapporte 0 appui, 0 relâchement. L’instant indiqué est le début de la requête du PC. Les routes télémétrie et actionneurs sont lues successivement.

| Télémétrie (s) | Appuis filtrés | Relâchements | Soumissions et fins locales de la lecture actionneurs voisine |
|---:|---:|---:|---:|
| 95,152 | 0 | 0 | 0 |
| 97,230 | 2 | 2 | 2 |
| 99,197 | 6 | 6 | 6 |
| 101,410 | 10 | 10 | 10 |
| 103,502 | 12 | 11 | 12 |
| 109,285 | 12 | 11 | 12 |
| 111,229 | 12 | 12 | 12 |

Sur cette fenêtre, 32 fronts bruts au dernier diagnostic pour 12 cycles filtrés. Le compteur reste à 12 pendant le maintien et au relâchement. L’opérateur confirme avoir réalisé 12 appuis et observé le passage de 0 à 12 sur le téléviseur. **PASS fonctionnel pour Volume + sur cet appareil**, sur la série complète. Seule la variation totale est rapportée. Ni fréquence réelle ni portée maximale mesurées. Aucun autre code testé.

La fenêtre de +95,061 à +117,395 s incluses, selon le début de requête, contient 102 réponses conformes sur 102. Sur la capture complète de 321,006 s, déplacement et changements d’alimentation compris, 526 réponses conformes et 107 expirations sur 633 requêtes. Deux changements de démarrage détectés à +95,061 et +162,509 s. Le second survient après l’essai et sa cause n’est pas confirmée. Aucune conclusion d’endurance sur cette capture.
