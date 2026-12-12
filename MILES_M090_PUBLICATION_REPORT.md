# MILES — Rapport de publication M090

12 décembre 2026 · ESP32 classique · `0.1.0-dev.1`

## Périmètre et état Git

Branche autorisée `feature/miles-firmware-v0.1.0` du dépôt `IopjklAd/Milescorp`. Avant la mission, le HEAD local et la référence distante retournaient tous deux `dfa42d23aa77b4232a160078de26ea6db92d537c`. L’index était vide. Le worktree contenait les treize modifications du firmware auditées et les fichiers de qualification des étapes 88.12–89.

Le lot est limité au firmware ESP32 classique, à son banc de qualification et aux documents MILES associés. Les fichiers de Stan, le firmware ESP32-S3, l’API PC et l’ISO Debian restent hors du diff. Les règles existantes d’`AGENTS.md` sont conservées et les règles de publication ont été ajoutées. Une adresse personnelle a été retirée de ce document, et un chemin de profil a été retiré d’un commentaire du pilote et des valeurs par défaut du lanceur. Le rapport de qualification et les preuves publiques utilisent des chemins relatifs.

## Audit des modifications

| Groupe | Vérifications effectuées |
| --- | --- |
| Bouton, configuration et types | Publication périodique après stabilisation, anti-rebond, absence initiale et statut de distance inconnu. |
| Serveur HTTP, helpers et contrat JSON | Uptime du périphérique, fraîcheur et valeurs nulles, identité et rejet des syntaxes JSON invalides. |
| Gestionnaire VL53 et pilote | États d’acquisition, délais, reprise et propagation des états ST. |
| Wrapper PWFusion et plateforme ST | Lecture et écriture I²C contrôlées, reset et statut natif, protection des sorties et des délais. |
| Sources des tests et documents | Bancs natifs isolés du sketch, sources reproductibles, statut de développement et preuves expurgées. |

Le contrôle des fichiers candidats recherche des jetons, clés, configurations littérales, identifiants personnels et types d’artefacts exclus. Les chemins du lot ont été contrôlés par liste explicite. Les résultats d’audit portent sur l’index du commit, avec validation du diff et nouvelle comparaison de la branche distante juste avant le push.

## Audit des secrets historiques

L’analyse locale de l’ascendance du HEAD a porté sur 979 blobs texte distincts. Un blob de plus de 2 Mo et les contenus binaires sont restés hors de l’analyse. Elle a signalé un fichier hérité de test Wi-Fi qui contient une configuration littérale, déjà présent dans le commit distant de départ. Le blob hérité reste hors du diff M090, et ses valeurs ne figurent ni dans les preuves ni dans ce rapport. La validité des valeurs n’a pas été testée. Si elles sont encore actives, elles doivent être révoquées ou remplacées.

Cette recherche est heuristique. L’historique n’a pas été réécrit. Le lot M090 ne contient ni configuration Wi-Fi privée, ni base réelle, ni export de compilation.

## Tests et build

Le lanceur `hardware/packages/esp32-classic/native_qualification/run_qualification.ps1` a été exécuté intégralement en environnement local vierge. Il a compilé les neuf bancs, vérifié leurs résultats, produit les rapports GCOV et compilé le sketch avec la configuration Wi-Fi d’exemple. La campagne et la compilation ont renvoyé le code 0.

- **335 vérifications réussies, 0 échec**, dont 17 spécifications historiques indépendantes des sources réelles.
- **Flash** 1 085 683 / 1 310 720 octets. **RAM statique** 61 684 / 327 680 octets.
- **SHA-256 applicatif du build M090** `1651D352FE9F96ECFF31058BD8FF34214F8EEBB2304AF07E6A2D39737E1B8827`. Image de 1 085 840 octets conservée localement.
- [Résultats expurgés et empreintes](MILES_QUALIFICATION_EVIDENCE.md) · [Rapport complet de qualification](MILES_QUALIFICATION_REPORT.md)

Les copies de test et de compilation concordent avec le lot sur le code. Dans les copies MILES_FIRMWARE, integration, pilot, le commentaire du pilote contenait encore un chemin local retiré du lot public. La comparaison est identique après suppression de ce seul fragment de commentaire, avec le même nombre de lignes.

## Critères de clôture et risques

Verdict technique **PASS dans le périmètre logiciel testé**. La clôture de la publication exige que le SHA renvoyé par GitHub après le push soit égal au SHA du commit local. Le SHA du commit porteur de ce rapport et le contrôle distant sont donnés dans la clôture de mission, après écriture du commit.

La validation physique du capteur et du réseau reste à réaliser. Le risque d’émission I²C partielle reste ouvert. Les builds 88.12–89 ont produit des binaires de même taille et d’empreintes différentes, ce qui laisse la reproductibilité bit à bit à établir. Développement et qualification locale uniquement pour la portée du firmware.

## Fichiers du lot

- `AGENTS.md`
- `MILES_M090_PUBLICATION_REPORT.md`
- `MILES_QUALIFICATION_EVIDENCE.md`
- `MILES_QUALIFICATION_REPORT.md`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/DEVELOPMENT_STATUS.md`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/button_manager.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/contracts/json_contract.md`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/hardware_config.h`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/http_server.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/json_helpers.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/sensor_types.h`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/src/miles_vl53/PWFusion_VL53L3C.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/src/miles_vl53/PWFusion_VL53L3C.h`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/src/miles_vl53/vl53lx_platform.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/vl53l3cx_manager.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/vl53l3cx_manager.h`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/vl53l3cx_pilot.cpp`
- `hardware/packages/esp32-classic/MILES_FIRMWARE/vl53l3cx_pilot.h`
- `hardware/packages/esp32-classic/native_qualification/README.md`
- `hardware/packages/esp32-classic/native_qualification/button/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/button/test_button.cpp`
- `hardware/packages/esp32-classic/native_qualification/extended/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/extended/Wire.h`
- `hardware/packages/esp32-classic/native_qualification/extended/test_transport_extended.cpp`
- `hardware/packages/esp32-classic/native_qualification/http/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/http/WebServer.h`
- `hardware/packages/esp32-classic/native_qualification/http/WiFi.h`
- `hardware/packages/esp32-classic/native_qualification/http/esp_random.h`
- `hardware/packages/esp32-classic/native_qualification/http/test_http.cpp`
- `hardware/packages/esp32-classic/native_qualification/http/verify_http.py`
- `hardware/packages/esp32-classic/native_qualification/integration/test_integration.cpp`
- `hardware/packages/esp32-classic/native_qualification/integration/verify_integration.py`
- `hardware/packages/esp32-classic/native_qualification/manager/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/manager/test_vl53.cpp`
- `hardware/packages/esp32-classic/native_qualification/manager/vl53l3cx_pilot.h`
- `hardware/packages/esp32-classic/native_qualification/pilot/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/pilot/Wire.h`
- `hardware/packages/esp32-classic/native_qualification/pilot/mock_driver.cpp`
- `hardware/packages/esp32-classic/native_qualification/pilot/src/miles_vl53/PWFusion_VL53L3C.h`
- `hardware/packages/esp32-classic/native_qualification/pilot/src/miles_vl53/vl53lx_api.h`
- `hardware/packages/esp32-classic/native_qualification/pilot/test_pilot.cpp`
- `hardware/packages/esp32-classic/native_qualification/run_qualification.ps1`
- `hardware/packages/esp32-classic/native_qualification/transport/Arduino.h`
- `hardware/packages/esp32-classic/native_qualification/transport/Wire.h`
- `hardware/packages/esp32-classic/native_qualification/transport/test_transport.cpp`
- `hardware/packages/esp32-classic/native_qualification/transport/vl53lx_api.h`
- `hardware/packages/esp32-classic/native_qualification/transport/vl53lx_platform.h`
- `hardware/packages/esp32-classic/native_qualification/transport/vl53lx_platform_log.h`
