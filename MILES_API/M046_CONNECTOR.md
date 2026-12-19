# Connecteur ESP32 de l’API PC · M046

Branche de développement v0.2.0. [Qualification](../MILES_M046_QUALIFICATION_REPORT.md) · [Preuves](../MILES_M046_EVIDENCE.md) · [Migration](M046_MIGRATION.md).

## Choix du fournisseur

Le connecteur est **désactivé par défaut**. Le mode historique conserve son moniteur et les dépendances substituables, dont le simulateur. En mode capteurs, le cycle de vie FastAPI instancie un seul `ESP32Provider` par processus à la place du moniteur. Utiliser **un seul worker** pour une carte. Les diagnostics de ce flux sont dans `/api/v1/sensors/connector/status`. Les routes historiques `/api/v1/esp32` et leurs compteurs restent distincts. Aucune panne ne sélectionne le simulateur.

### Paramètres locaux pour un futur banc autorisé

| Variable | Défaut ou contrainte |
|---|---|
| `MILES_ESP32_SENSORS_ENABLED` | `false`. Le passage à `true` déclenche la migration puis la lecture réseau au démarrage |
| `ESP32_HOST` | Fournir explicitement une IPv4 privée, locale au lien ou de boucle locale |
| `ESP32_PORT` | 80, de 1 à 65535 |
| `MILES_ESP32_DEVICE_ID` | Adresse déclarée attendue en six octets hexadécimaux séparés par des deux-points, obligatoire en mode actif |
| `MILES_DATABASE_PATH` | Choisir impérativement une copie isolée pour les essais |
| `MILES_SENSOR_INTERVAL` | 2 s après chaque succès, de 0,25 à 300 s |
| `MILES_SENSOR_TIMEOUT` | 3 s par requête complète, de 0,1 à 30 s |
| `MILES_SENSOR_BACKOFF_MAX` | 30 s, de 1 à 600 s et au moins l’intervalle |

Ne versionner ni configuration locale ni identifiants. Le client HTTPX ignore les mandataires d’environnement, n’accepte pas les redirections et ne réutilise pas les cookies du sondage précédent. Une interrogation à la fois, sans file d’attente. Après échec, doublement de l’attente jusqu’au plafond, puis reprise de l’intervalle nominal dès le prochain succès. La reprise en environ 12,3 s de M091.3 est une observation. L’attente programmée et la durée de la requête peuvent retarder la détection. L’arrêt attend la fin de l’opération en cours. Les écritures et les agrégats du connecteur sont déportés hors de la boucle asynchrone.

## Contrat filaire retenu

Source de vérité pour cette intégration, [http_server.cpp de M091.3](https://github.com/IopjklAd/Milescorp/blob/ab4eabcc415463712a535b5a8d082f0da93ead01/hardware/packages/esp32-classic/MILES_FIRMWARE/http_server.cpp). Les exemples historiques M041 ne suffisent pas pour décoder une trame de cette carte.

- `GET /api/sensors`, HTTP 200, un seul `Content-Type: application/json` avec charset UTF-8 facultatif. Corps UTF-8 sans compression, au plus 16 384 octets. Vérification de la longueur annoncée, refus des clés dupliquées et des nombres hors format entier.
- Clés exactes de l’enveloppe `schema_version` = `1.0`, `firmware` = `MILES_FIRMWARE 0.1.0-dev.1`, `device_id`, `boot_id` (préfixe boot et quatre blocs hexadécimaux), `uptime_ms`, `sensors`. Identité locale attendue comparée sans distinction de casse. HTTP en clair, aucune authentification cryptographique, aucun moyen de prouver quel build utilise cette chaîne de version.
- Deux éléments, dans un ordre libre, avec `id`, `type`, `unit`, `online`, `reading`, `validity`, `sequence`, `sampled_at_ms`, `age_ms`, `error`. Seul `distance_01` ajoute `range_status`. Le code [de validation](app/models/esp32_sensors.py) refuse les extensions inconnues pour empêcher une interprétation silencieuse.
- `distance_01` de type `distance`, en mm, accepte en état valide de 1 à 4 000 avec statut natif 0. Statut 255 encodé en null. Une distance valide au sens du pilote reste **sans qualification métrologique**. `button_01` de type `binary`, unité `1`, accepte les entiers 0 et 1. Un bouton ouvert et un bouton débranché peuvent être indiscernables.
- `valid` porte une valeur. `invalid` indique une acquisition inexploitable. `stale` prévaut à partir de 5 000 ms. `unavailable` exige online faux et des compteurs de mesure nuls au sens JSON. Seul l’état valide retourne une valeur. Une erreur de transport, de contrat ou de stockage invalide la vue courante des deux capteurs jusqu’au prochain succès.

## Consultation sous `/api/v1/sensors`

L’inventaire et le détail ajoutent `data_validity` et `error`. En mode actif, `/{id}/last` fournit l’état courant, y compris au démarrage, avec valeur éventuellement null, origine, diagnostic et métadonnées temporelles. Un identifiant inconnu y donne 404. L’origine `real` désigne la chaîne d’ingestion utilisée. Les trames du banc restent synthétiques.

`/availability` distingue présence et fraîcheur. `/{id}/history` et `/telemetry` consultent uniquement les publications valides de la carte choisie. Historique par ordre d’insertion décroissant, filtres inclusifs avec fuseau sur l’acquisition estimée. Télémétrie par capteur et unité, dernière réception par maximum UTC. Une publication devenue périmée après coup reste une acquisition historiquement valide. `/connector/status` expose activation, erreurs, délais et compteurs depuis le lancement sans adresse ni corps HTTP.

## Horloges et limites

L’âge déclaré doit égaler la différence modulo 2³² entre uptime et instant embarqué. Estimation UTC à la première observation par soustraction de cet âge à la réception PC. Le délai réseau, la sérialisation et l’erreur d’horloge du PC restent inclus. Les filtres calendaires subissent les corrections de l’horloge hôte. La progression et la déduplication utilisent les compteurs embarqués. La fraîcheur courante utilise une échéance monotone que la répétition d’une trame ne peut repousser. Une correction UTC vers le passé peut rendre les dates de l’inventaire temporairement nulles. Après redémarrage du processus, l’échéance est reconstruite à la première trame acceptée. Une réponse gelée ou rejouée dès ce démarrage ne peut pas être authentifiée.

## Extension M046.1

Les sections précédentes décrivent le profil historique 1.0. Voir le [contrat 1.1 et le diagnostic des sorties](M046_1_CONNECTOR.md) pour le profil M092 et la migration additive.
