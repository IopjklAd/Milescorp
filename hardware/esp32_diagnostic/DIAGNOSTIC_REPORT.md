# Rapport de diagnostic — ESP32 Dev Module + modules MILES

## Cible
- Carte : ESP32 Dev Module (ESP32-D0WD-V3, NodeMCU ESP-32S V1.1)
- Moniteur série : 115200 bauds
- Compilation : `esp32:esp32:esp32` — OK (366011 octets flash, 34284 octets RAM globale)

## Bibliothèque retenue
- `PWFusion_VL53L3C` 1.0.0 (architecture `*`, générique VL53L3C/X).
- La bibliothèque officielle DFRobot `DFRobot_VL53L3CX` a été testée : elle ne compile pas pour ESP32 (usage de `SerialUSB`, dépendance X-NUCLEO) sans modification. Elle n'est donc pas retenue.
- La bibliothèque STM32duino VL53L3CX est limitée à l'architecture `stm32` et n'est pas compatible ESP32.

## Point technique important (DFRobot)
- La documentation DFRobot indique que pour ESP32, la taille du buffer I2C doit être augmentée à 256 octets.
- Le code appelle donc `Wire.setBufferSize(256)` avant `Wire.begin(...)`.
- XSHUT est documenté comme `Reset`, actif bas : séquence LOW 100 ms puis HIGH 100 ms.

## Diagnostic complémentaire ajouté
- `i2c_pins` : compare l'ordre mission (SDA=22, SCL=21) et l'ordre par défaut ESP32 (SDA=21, SCL=22).
- `tof_test` : si le capteur est absent sur les pins mission, teste automatiquement l'ordre par défaut.
- `xshut_test` : initialise le GPIO16 et teste les deux niveaux avec des délais plus longs.

## Problèmes confirmés
1. Le bouton reste « relâché » si GPIO5 ne descend pas à 0 : cause probablement matérielle (câblage, bouton, pull-up externe). L'état brut est affiché via `gpio`.
2. La mesure VL53L3CX invalide est rejetée et jamais convertie en distance valide.
3. XSHUT HIGH mais capteur absent à `0x29` : problème de bus/alimentation/câblage à vérifier physiquement.
4. L'émission IR optique n'est pas vérifiable sans récepteur.

## Points encore incertains
- Compatibilité physique réelle de `PWFusion_VL53L3C` avec le module DFRobot SEN0378.
- Polarité/niveau réel de XSHUT sur ce module.
- GPIO5 et GPIO4 sont des broches de strapping : ne pas forcer un mauvais niveau au démarrage.
- Ordre réel des broches I2C sur le montage (mission vs défaut ESP32).

## Tests à effectuer physiquement
1. `scan_i2c` : doit afficher `0x29`.
2. `i2c_pins` : indique quel ordre SDA/SCL voit le capteur.
3. `tof_test` : doit afficher une distance positive.
4. `xshut_test` : LOW absent, HIGH présent.
5. `button` + appui manuel : doit basculer APPUI/RELACHE.
6. `ir_test` : confirmation optique uniquement avec un récepteur IR.
7. `led_on` / `led_off` : vérification visuelle si LED câblée.

## Câblage à vérifier
- VCC modules : 3.3 V (ou 5 V si le module l'exige, masse commune obligatoire).
- SDA GPIO22, SCL GPIO21, XSHUT GPIO16 selon la mission.
- Bouton entre GPIO5 et GND, normalement ouvert.
- LED anode via 330 Ω sur GPIO13, cathode GND.
- Ne jamais appliquer 5 V sur un GPIO.
- Ne jamais connecter une LED sans résistance.
