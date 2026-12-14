# M092 · Plan de raccordement ESP32 classique

**Plan logique validé sur schémas et code. Montage physique en attente.** Le 13 décembre 2026, l’opérateur a confirmé la puce ESP32-D0WD-V3 révision 3.1 avec flash 4 Mo, le PIR Grove 101020793, le bouton R1381B, la LED verte avec résistance de 220 Ω et l’émetteur Grove 101020026. Il reste à identifier la carte porteuse, le module ESP32 et le télémètre présumé DFRobot SEN0378. La taille de flash ne démontre ni l’absence de PSRAM ni la disponibilité de toutes les broches.

**Ne pas modifier le montage avant ces contrôles.** Tout changement de raccordement se fait USB et autres alimentations débranchés. Le plan ci-dessous concerne uniquement le profil complet classique. Les numéros GPIO sont les numéros logiques de la puce. Ils ne désignent pas la position du contact sur la carte.

## Tableau fil à fil

| Module | Contact du module | Destination prévue | Condition |
|---|---|---|---|
| DFRobot SEN0378 V1.0 présumé | P1.1 + | 3V3 | Seulement si le modèle et la sérigraphie correspondent |
| | P1.2 − | GND commun | |
| | P1.3 SCL | GPIO21 | Horloge 100 kHz |
| | P1.4 SDA | GPIO22 | Données, adresse 0x29 |
| | P1.5 XSHUT | GPIO16 | Reset actif bas, vérifier que le module ESP32 laisse cette broche libre |
| | P1.6 GPIO1 | Non connecté | Interruption du capteur inutilisée |
| Grove Digital PIR 101020793 | J1.1 SIG | GPIO27 | Entrée numérique active haute |
| | J1.2 NC | Non connecté | Isoler le fil |
| | J1.3 VCC_IN | **3V3 exclusivement en liaison directe** | R2 tire SIG vers VCC_IN |
| | J1.4 GND | GND commun | |
| Bouton R1381B | Une borne du contact | GPIO5 | INPUT_PULLUP, actif bas |
| | Autre borne | GND commun | Contact normalement ouvert, sans polarité |
| Grove IR 101020026 | J1.1 TX ou SIG | GPIO4 | Sortie RMT, repos bas |
| | J1.2 NC | Non connecté | Isoler le fil |
| | J1.3 VCC | 3V3 | Alimentation du module à transistor, vérifier le courant disponible |
| | J1.4 GND | GND commun | |
| LED verte classique | Anode + | GPIO13 **via la résistance série de 220 Ω** | GPIO13 → 220 Ω → anode |
| | Cathode − | GND commun | Vérifier le méplat ou la fiche de la LED si les pattes ont été coupées |

Se fier aux inscriptions et au repérage du connecteur, jamais uniquement aux couleurs ni à une orientation supposée. NC reste isolé. Ne jamais injecter de 5 V sur une entrée ESP32. Aucun module sonore. Ne pas relier plusieurs sources d’alimentation entre elles.

## Vérification électrique

- **PIR**. Le [schéma Seeed du 101020793](https://files.seeedstudio.com/products/101020793/document/Hardware_Schematic_SCH.pdf) montre un régulateur interne, Q1 et R2 de 4,7 kΩ entre SIG et VCC_IN. Avec VCC_IN à 5 V, SIG pourrait donc monter vers 5 V. Le [Digital PIR](https://wiki.seeedstudio.com/Grove-Digital-PIR-Sensor/) accepte 3 à 5 V et signale la détection par un niveau haut. La réponse annoncée sous une seconde ne fixe pas le temps de maintien. La plage 1 à 25 s d’un autre PIR Grove ne s’applique pas comme critère. Garde logicielle 60 s puis filtre 30 ms, nouvelle lecture stable toutes les 2 s. Un débranchement peut laisser GPIO27 flottant.
- **Télémètre**. La [fiche DFRobot](https://wiki.dfrobot.com/sen0378/) donne les six contacts et la plage 3,3 à 5 V. Sur le [schéma SEN0378 V1.0](https://dfimg.dfrobot.com/wiki/20571/SEN0378_tof-distance-ranging-sensor_schematics_1.0.pdf), Q1 et Q2 adaptent les niveaux et les résistances de tirage externes au capteur remontent SDA et SCL à VCC du module. D1 et R2 sont présents sur le circuit XSHUT. Retenir 3,3 V et ne pas ajouter de tirages vers 5 V. Vérifier visuellement le modèle avant d’appliquer ce repérage.
- **Bouton**. Le [R1381B](https://www.gotronic.fr/art-bouton-poussoir-r1381b-33055.htm) est un contact momentané OFF-(ON). Laisser le bouton relâché au démarrage et pendant un reset, GPIO5 étant une broche de strapping. Un contact débranché est indiscernable du repos pour le logiciel.
- **Émetteur**. La [fiche Seeed](https://wiki.seeedstudio.com/Grove-Infrared_Emitter/) donne 3,3 ou 5 V. Le [schéma Eagle v1.1](https://files.seeedstudio.com/wiki/Grove-Infrared_Emitter/res/Grove-Infrared_Emitter_eagle_files.zip) relie TX à la base de Q1 via 1 kΩ et à la masse via 22 kΩ. La LED infrarouge est pilotée par le transistor. La patte TX est une entrée du module. La version v1.2 est décrite comme une modification de C1. Vérifier la révision sur le circuit.
- **LED**. À 3,3 V nominal, courant estimé (3,3 − Vf) / 220. Par exemple 5,9 mA si Vf = 2,0 V ou 5,0 mA si Vf = 2,2 V. Ces valeurs sont des hypothèses de calcul. Vérifier la polarité et le courant admissible de la LED réelle. Ne pas la raccorder sans résistance.

## Ressources et critères avant raccordement

Les sept GPIO sont distincts et le compilateur vérifie l’unicité. GPIO27 est numérique, sans lecture ADC2 pendant le Wi-Fi. Le firmware appelle Wire.begin avec SDA 22 puis SCL 21. Conserver cette inversion explicite. GPIO13 exclut l’usage simultané du JTAG sur ce contact. Un bloc RMT suffit aux 34 symboles. Aucun canal LEDC ni second pilote IR n’est attaché. [GPIO Espressif](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html) · [Fiche ESP32](https://documentation.espressif.com/esp32_datasheet_en.pdf) · [RMT ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/rmt.html).

Avant d’autoriser le montage, vérifier le marquage du module ESP32, la carte et ses deux rangées de broches, l’absence d’usage interne de GPIO16 et la capacité du régulateur 3V3 sous pointes combinées Wi-Fi et IR. Si GPIO16 est réservé, suspendre cette affectation et synchroniser le schéma avec une adaptation du firmware. Comparer les six inscriptions du télémètre à P1 et vérifier les connecteurs Grove. Si nécessaire, demander des photos hors tension en masquant les identifiants inutiles. Le contrôle documentaire ne mesure ni les tensions ni le courant total du montage réel.
