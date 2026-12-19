# M046.1 · Compatibilité de l’API PC avec M092

**PASS hors ligne · 475/475 contrôles réussis.** Essais le 18 décembre 2026, vérification des sources le 19 décembre. Qualification physique réservée à M047.

[Preuves et reproduction](MILES_M046_1_EVIDENCE.md) · [Contrat du connecteur](MILES_API/M046_1_CONNECTOR.md) · [Suivi et préparation M093](docs/coordination/M046_1.md) · [Référence M046](MILES_M046_QUALIFICATION_REPORT.md)

Le connecteur de la branche `feature/miles-api-v0.2.0-sensors` reste désactivé par défaut. Activé pour une carte identifiée, il reconnaît deux couples stricts de schéma et de firmware. Les capteurs 1.0 conservent leurs routes. En 1.1, le PIR rejoint l’inventaire et les historiques. Le diagnostic IR et LED est consultable séparément en lecture seule. Aucune commande ajoutée.

| Vérification | Résultat |
|---|---|
| Référence avant développement | 325 historiques et 103 M046 réussis |
| Non-régression sur le candidat | 325/325 et 103/103 |
| M046.1 | 47/47, dont rejeu du sketch natif, socket locale et 1 000 trames virtuelles |
| Total candidat | 475/475, aucun échec |

## Modifications

- Le [décodeur](MILES_API/app/models/esp32_sensors.py) et le [fournisseur](MILES_API/app/providers/esp32.py) vérifient les versions, l’inventaire, la fraîcheur, les horodatages et les sorties. Un défaut de la route actionneurs ne supprime pas une mesure déjà validée.
- L’[écriture atomique](MILES_API/app/services/esp_store.py) et le [schéma](MILES_API/app/services/schema.py) conservent le dernier changement du PIR dans une extension additive à SQLite v3. Les redémarrages, relectures et débordements de compteurs sont couverts.
- Le [service](MILES_API/app/services/esp_service.py) et les [routes](MILES_API/app/routes/sensors.py) séparent les statistiques du mouvement et du bouton. La somme par unité additionne leurs effectifs. Les diagnostics ne figurent pas dans les mesures.
- Le [banc de test](MILES_API/tests/test_m046_1.py) et le [rejeu expurgé](MILES_API/tests/m046_1_replay.json) vérifient 19 trames de capteurs et un diagnostic issus du banc C++ de M092-Q.

## Limites

Le programme embarqué ne fournit ni preuve de réception TV, ni identifiant de démarrage dans sa réponse actionneurs. Les deux GET sont successifs. Un redémarrage entre eux reste possible. L’échéance de cinq secondes du diagnostic mesure son âge côté PC. Le protocole HTTP reste en clair. Un PIR physiquement absent peut présenter un niveau électrique plausible. Les mesures de distance ne sont pas étalonnées.

La campagne M092 reste PARTIAL, avec LED à remplacer, redémarrage inexpliqué et endurance à reprendre. Voir le [bilan M092 publié](https://github.com/IopjklAd/Milescorp/blob/a337d7957710015274ab19776ccd5606265fdfe1/MILES_M092_COMPTE_RENDU.md). Aucun déploiement, accès à l’ESP32 ou changement du firmware pendant M046.1.
