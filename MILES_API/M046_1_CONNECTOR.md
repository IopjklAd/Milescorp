# Connecteur ESP32 · Contrats M046.1

Les [paramètres M046](M046_CONNECTOR.md) restent applicables, notamment le mode désactivé par défaut, un worker par carte et la sélection explicite d’une identité locale. Aucun basculement automatique vers un simulateur.

| Schéma JSON | Firmware attendu | Capteurs uniques | Lectures embarquées |
|---|---|---|---|
| 1.0 | MILES_FIRMWARE 0.1.0-dev.1 | distance_01, button_01 | GET /api/sensors |
| 1.1 | MILES_FIRMWARE 0.1.0-dev.2 | distance_01, button_01, motion_01 | GET /api/sensors puis GET /api/actuators |

Le préfixe public reste `/api/v1/sensors`. Au démarrage, l’inventaire initial est le profil historique en attente. La première trame validée sélectionne l’inventaire effectif. Un changement de firmware au sein du même démarrage est refusé. Un ancien démarrage déjà remplacé ne peut pas reprendre la main.

## PIR

`motion_01` est une entrée binaire, unité `1`. Zéro est un repos observé. Une mesure indisponible, invalide ou périmée est masquée par null. Le préchauffage et la désactivation donnent respectivement warming_up et not_configured. Le champ obligatoire changed_at_ms du PIR reste null avant le premier changement. Il conserve son horodatage embarqué lors des publications périodiques. Les écarts temporels sont contrôlés modulo 2³² avec une hypothèse de demi-période. Un dernier changement vieux de 2³¹ ms ou davantage peut donc être refusé.

Consulter l’inventaire, `/motion_01`, `/motion_01/last` (metadata.changed_at_ms), `/motion_01/history`, `/availability` et `/telemetry`. L’historique conserve les publications valides. Les statistiques distinguent les deux entrées binaires. measurements_by_unit additionne les effectifs de même unité.

## Diagnostic en lecture seule

`GET /api/v1/sensors/connector/actuators` consulte la mémoire du fournisseur. Il ne déclenche aucun GET supplémentaire sur la carte. Exemple synthétique de diagnostic disponible.

```json
{"available":true,"error":null,"received_utc":"2026-01-01T00:00:00+00:00","led":{"commanded_on":false},"ir":{"armed":false,"busy":false,"fault":false,"submitted":12,"completed_local":12,"received":null}}
```

commanded_on est une consigne. completed_local compte les fins du périphérique RMT. received doit rester null. Sans donnée utilisable, available est faux, led, ir et received_utc sont nuls et error indique le motif, dont disabled, waiting, unsupported, stale, timeout ou inactive. Le statut du connecteur ajoute schema_version et actuator_failures.

Chaque lecture a son propre délai maximal. Le cycle 1.1 peut donc prendre deux délais réseau plus l’écriture et la temporisation. Une panne des sorties masque leur diagnostic et incrémente leur compteur. Une panne capteurs masque également les sorties et déclenche la reprise progressive M046. Aucune valeur IR n’est ajoutée aux agrégats ou conservée sur disque. Un diagnostic reçu depuis cinq secondes n’est plus présenté comme actuel.

## SQLite et retour arrière

L’initialisation du schéma connecteur crée la table esp_motion, liée à esp_publication.id par une clé primaire et étrangère. Une ligne par publication PIR en ligne, y compris si changed_at_ms vaut null. L’extension est idempotente et conserve user_version 3, les tables et les lignes historiques. Une base déjà en v3 passe par cette initialisation même connecteur désactivé. Les bases v2 restent en v2 tant que le connecteur est désactivé.

Avant un futur essai réel, choisir une copie isolée cohérente hors dépôt. Pour revenir exactement à M046, arrêter le processus et restaurer le code et la copie antérieure ensemble. Une ancienne API ne sait pas traiter le PIR ni séparer convenablement ses statistiques.
