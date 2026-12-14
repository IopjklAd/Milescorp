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
