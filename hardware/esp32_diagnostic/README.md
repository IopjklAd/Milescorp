# MILES — Diagnostic matériel ESP32 (ESP32 Dev Module)

Programme indépendant de test des modules connectés à une carte ESP32 classique.
Ne modifie pas et ne dépend pas de l'application Python MILES.

## Cible
- Carte : ESP32 Dev Module (ESP32-D0WD-V3)
- Moniteur série : 115200 bauds
- FQBN : `esp32:esp32:esp32`

## Câblage
| Module | Signal | GPIO |
|---|---|---|
| VL53L3CX (DFRobot SEN0378) | SCL | 21 |
| VL53L3CX | SDA | 22 |
| VL53L3CX | XSHUT | 16 |
| Émetteur IR Grove | TX | 4 |
| Bouton R1381B | borne | 5 → GND |
| LED optionnelle | anode (+330 Ω) | 13 → GND |

## Bibliothèques
- Arduino core ESP32 4.0.0
- `PWFusion_VL53L3C` 1.0.0 (générique)

## Compilation / téléversement
```
arduino-cli compile --fqbn esp32:esp32:esp32 hardware/esp32_diagnostic
arduino-cli upload --fqbn esp32:esp32:esp32 -p COMx hardware/esp32_diagnostic
arduino-cli monitor -p COMx -c baudrate=115200
```

## Commandes série
`help`, `status`, `distance`, `button`, `gpio`, `ir_test`, `led_on`, `led_off`, `scan_i2c`, `xshut_test`, `tof_test`, `auto_test`.

## Messages
- `PASS` : test réussi.
- `FAIL` : échec confirmé.
- `NON TESTABLE` : nécessite une validation physique ou un équipement externe.

## Limites
- La compilation ne prouve pas le fonctionnement matériel.
- L'émission IR optique n'est pas vérifiable sans récepteur.
- La détection I2C ne prouve pas que le capteur mesure correctement.
- Les mesures invalides sont rejetées, jamais converties en distance valide.
