# MILES — Preuves de qualification expurgées

Rejeu M090 du lanceur de qualification sur le worktree de la branche firmware. Les éléments ci-dessous proviennent des sorties natives, de GCOV et du manifeste de compilation. Les journaux détaillés restent locaux. Cette synthèse exclut les chemins personnels, identifiants, fichiers de configuration et objets compilés.

## Campagnes M090

| Banc | Réussies | Échecs | Code |
| --- | ---: | ---: | ---: |
| Helpers JSON réels | 16 | 0 | 0 |
| Spécifications historiques indépendantes | 17 | 0 | 0 |
| Gestionnaire bouton | 10 | 0 | 0 |
| Gestionnaire VL53 | 42 | 0 | 0 |
| Pilote MILES | 42 | 0 | 0 |
| Transport historique | 34 | 0 | 0 |
| Transport étendu | 63 | 0 | 0 |
| Serveur HTTP réel | 99 | 0 | 0 |
| Parcours du sketch réel | 12 | 0 | 0 |
| **Total** | **335** | **0** | **0** |

## GCOV M090 · fichiers de production

| Banc | Fichier | Lignes couvertes |
| --- | --- | ---: |
| json | json_helpers.cpp | 71/124 |
| button | button_manager.cpp | 37/37 |
| manager | vl53l3cx_manager.cpp | 179/187 |
| pilot | vl53l3cx_pilot.cpp | 95/95 |
| transport | PWFusion_VL53L3C.cpp | 43/110 |
| transport | vl53lx_platform.cpp | 41/133 |
| extended | PWFusion_VL53L3C.cpp | 101/111 |
| extended | vl53lx_platform.cpp | 80/133 |
| http | http_server.cpp | 282/286 |
| http | wifi_manager.cpp | 59/62 |
| http | json_helpers.cpp | 110/124 |

## Compilation ESP32 M090

- Code 0 pour `esp32:esp32:esp32` avec Arduino CLI 1.6.0 et le core ESP32 4.0.0.
- Flash 1085683 / 1310720 octets. RAM statique 61684 / 327680 octets.
- Image applicative de 1085840 octets, SHA-256 `1651D352FE9F96ECFF31058BD8FF34214F8EEBB2304AF07E6A2D39737E1B8827`.

[Rapport 88.12–89](MILES_QUALIFICATION_REPORT.md) · [Rapport M090](MILES_M090_PUBLICATION_REPORT.md)
