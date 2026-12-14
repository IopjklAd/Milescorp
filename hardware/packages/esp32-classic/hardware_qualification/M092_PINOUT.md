# M092 · Plan de raccordement ESP32 classique

**14 décembre 2026 · Banc M092-B.** L’opérateur confirme une carte hors tension sans périphérique raccordé. Puce ESP32-D0WD-V3 révision 3.1 avec flash 4 Mo, DFRobot VL53L3CX SEN0378, bouton R1381B, PIR Grove 101020793, LED verte 220 Ω et émetteur Grove 101020026. Téléviseur de test LG 49LF5400-ZB. Le plan est vérifié sur sources et schémas. La référence de la carte porteuse et la capacité effective du régulateur restent inconnues.

**Toutes les connexions se préparent hors tension, câble USB et autres sources débranchés.** Les numéros GPIO désignent les signaux de la puce, pas la position des contacts. Ne pas rebrancher l’alimentation entre les étapes du tableau. Si une broche est ambiguë, laisser le fil isolé. Ne jamais utiliser un contact 5V ou VIN à la place du 3V3.

## Ordre de préparation

| Quand | Opération | Vérification avant de continuer |
|---|---|---|
| 1 · Maintenant, hors tension | Préparer une masse commune et une distribution 3V3 distincte sur la plaque, puis installer le bouton | Aucun pont 3V3–GND. La borne libre du bouton va à GPIO5, jamais au 3V3 |
| 2 · Même montage hors tension | Reprendre le SEN0378 sur les mêmes signaux qu’en M091.3 | Respecter SDA 22 et SCL 21. XSHUT uniquement si GPIO16 libre, voir la réserve ci-dessous |
| 3 · Hors tension | Ajouter le PIR, puis la LED avec sa résistance | SIG sur 27, LED sur 13. Le PIR doit être présent pour utiliser le profil complet |
| 4 · En dernier | Préparer les fils de l’émetteur IR séparément | Attendre la vérification du budget 3V3 avant de le raccorder. Aucune émission au montage |
| 5 · Mise sous tension différée | Contrôler chaque fil et la polarité des alimentations | Vérifier GPIO16, le régulateur, les rails et l’absence de court-circuit. Le premier démarrage et le téléversement M092 sont des étapes ultérieures |

Pour les câbles Grove standard, le jaune porte en général le signal, le blanc est inutilisé ici, le rouge est VCC et le noir est GND. Les inscriptions SIG/TX, NC, VCC et GND et le sens du connecteur priment sur les couleurs. L’exemple Seeeduino du fabricant ne définit pas la tension du présent banc ESP32. Sur plaque d’essai, vérifier aussi les éventuelles coupures au milieu des rails d’alimentation.

## Tableau fil à fil

| Module | Contact du module | Destination prévue | Condition |
|---|---|---|---|
| DFRobot SEN0378 | P1.1 + | 3V3 | Repère + du connecteur P1 |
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
- **Télémètre**. La [fiche DFRobot](https://wiki.dfrobot.com/sen0378/) donne les six contacts et la plage 3,3 à 5 V. Sur le [schéma SEN0378 V1.0](https://dfimg.dfrobot.com/wiki/20571/SEN0378_tof-distance-ranging-sensor_schematics_1.0.pdf), Q1 et Q2 adaptent les niveaux et les résistances de tirage externes au capteur remontent SDA et SCL à VCC du module. D1 et R2 sont présents sur le circuit XSHUT. Retenir 3,3 V et ne pas ajouter de tirages vers 5 V. Suivre les repères imprimés sur le module. Sa broche GPIO1 ne se relie pas au TX série de l’ESP32.
- **Bouton**. Le [R1381B](https://www.gotronic.fr/art-bouton-poussoir-r1381b-33055.htm) est un contact momentané OFF-(ON). Laisser le bouton relâché au démarrage et pendant un reset, GPIO5 étant une broche de strapping. Un contact débranché est indiscernable du repos pour le logiciel.
- **Émetteur**. La [fiche Seeed](https://wiki.seeedstudio.com/Grove-Infrared_Emitter/) donne 3,3 ou 5 V. Le [schéma Eagle v1.1](https://files.seeedstudio.com/wiki/Grove-Infrared_Emitter/res/Grove-Infrared_Emitter_eagle_files.zip) relie TX à la base de Q1 via 1 kΩ et à la masse via 22 kΩ. La LED infrarouge est pilotée par le transistor. La patte TX est une entrée du module. La version v1.2 est décrite comme une modification de C1. Le repère TX du Grove se relie à GPIO4, jamais au TX de la console série.
- **LED**. À 3,3 V nominal, courant estimé (3,3 − Vf) / 220. Par exemple 5,9 mA si Vf = 2,0 V ou 5,0 mA si Vf = 2,2 V. Ces valeurs sont des hypothèses de calcul. Vérifier la polarité et le courant admissible de la LED réelle. Ne pas la raccorder sans résistance.

## Ressources et critères avant raccordement

Les sept GPIO sont distincts et le compilateur vérifie l’unicité. GPIO27 est numérique, sans lecture ADC2 pendant le Wi-Fi. Le firmware appelle Wire.begin avec SDA 22 puis SCL 21. Conserver cette inversion explicite. GPIO13 exclut l’usage simultané du JTAG sur ce contact. Un bloc RMT suffit aux 34 symboles. Aucun canal LEDC ni second pilote IR n’est attaché. [GPIO Espressif](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html) · [Fiche ESP32](https://documentation.espressif.com/esp32_datasheet_en.pdf) · [RMT ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/rmt.html).

Les broches et les gestionnaires du bouton et du télémètre sont inchangés depuis [M091.3](../../../../MILES_M091_3_QUALIFICATION_REPORT.md), où le retour des mesures a été observé sur trois redémarrages. Cela justifie de réutiliser le plan sur le même matériel. Cela ne démontre ni l’absence d’un autre usage de GPIO16 ni la capacité du rail avec deux modules supplémentaires.

**GPIO16.** Sur les [DevKitC documentées par Espressif](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html), IO16 est disponible avec WROOM ou SOLO-1 et réservé avec WROVER. Le nom de la puce et les 4 Mo de flash ne suffisent pas à distinguer ces cartes. Reprendre le contact XSHUT connu sur la même carte si son affectation est confirmée. Ne pas assimiler une broche RX quelconque à GPIO16. Si IO16 est réservé ou douteux, laisser XSHUT en attente **et garder la carte hors tension**. Le firmware pilote GPIO16 dès le démarrage, même sans ce fil. Une autre affectation imposerait de modifier aussi le logiciel.

**Alimentation.** Le courant disponible pour les modules dépend du régulateur de la carte et de sa marge lors des pointes Wi-Fi et IR. Il n’est pas établi par la référence de la puce. Le schéma justifie les niveaux logiques à 3,3 V. Aucun essai sous charge M092 n’a encore eu lieu.

**Après autorisation et installation vérifiée de M092.** Laisser le bouton relâché au démarrage. Attendre la stabilisation du PIR (60 s puis filtrage de 30 ms). Observer séparément le repos, le bouton, la cible de distance, le mouvement et la LED. Prévoir ensuite un seul essai Volume + supervisé sur le téléviseur de l’opérateur selon le [contrat IR](M092_HTTP.md). Procéder ensuite aux essais simultanés et à la stabilité réelle. Toute modification du câblage exige une nouvelle coupure complète.
