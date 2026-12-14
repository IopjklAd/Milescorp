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
