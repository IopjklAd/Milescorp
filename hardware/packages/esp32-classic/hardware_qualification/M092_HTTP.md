# M092 · Contrat HTTP/JSON 1.1

Firmware de développement `MILES_FIRMWARE 0.1.0-dev.2`. Serveur HTTP local sur le port 80. Pas d’authentification cryptographique. Un seul en-tête Content-Type par réponse. Ne pas ouvrir ce service à Internet. Ne pas publier les corps bruts qui peuvent contenir des identifiants réseau.

## Neuf routes

Les routes historiques restent `GET /` (HTML), `GET /api/health`, `GET /api/status`, `GET /api/ping`, `POST /api/echo`, `GET /api/telemetry`, `GET /api/capabilities` et `GET /api/sensors`. Les routes API répondent en JSON. Le nouveau `GET /api/actuators` est exclusivement diagnostique. Un POST sur cette route retourne 404. Aucune commande HTTP d’émission.

### Instantané des entrées

`GET /api/sensors` contient exactement `schema_version` = `"1.1"`, `firmware`, `device_id`, `boot_id`, `uptime_ms` et `sensors`. L’identité déclarée est l’adresse du périphérique. Le marqueur de repli `esp32_unknown` ne suffit pas pour l’accepter. Le démarrage a un identifiant aléatoire indépendant du Wi-Fi.

| id | type | unit | reading valide | Champ particulier |
|---|---|---|---|---|
| distance_01 | distance | mm | entier de 1 à 4 000 | range_status, 0 pour une distance valide, null pour statut absent ou 255 |
| button_01 | binary | 1 | entier 0 relâché, 1 appuyé | aucun |
| motion_01 | binary | 1 | entier 0 au repos, 1 en détection | changed_at_ms, null jusqu’au premier changement confirmé |

Chaque objet porte aussi `online`, `validity`, `sequence`, `sampled_at_ms`, `age_ms` et `error` (chaîne ou null). Seul `valid` autorise une valeur. Les états `invalid`, `stale` et `unavailable` masquent la lecture. L’indisponibilité met online à faux, les trois compteurs de mesure à null et les champs particuliers à null. À partir de 5 000 ms d’âge, la donnée disponible devient périmée. L’âge est la différence non signée modulo 2³² entre uptime et acquisition. Les compteurs peuvent revenir à zéro.

Le bouton conserve ses 50 ms d’anti-rebond. Le PIR publie `unavailable` avec `warming_up` pendant la stabilisation, puis attend un niveau stable 30 ms. Le premier niveau n’est pas assimilé à un changement. Chaque transition confirmée met à jour `changed_at_ms`. Une nouvelle lecture stable est publiée toutes les 2 s sans changer cet horodatage. L’option de compilation `MILES_PIR_FITTED=0` déclare le PIR absent (`not_configured`). Le profil complet par défaut suppose un PIR physiquement raccordé. Le bouton et le PIR sont lus dans la boucle. Les impulsions entre lectures peuvent être manquées.

Une requête HTTP lit le cache. Elle ne crée aucune publication. Les acquisitions internes du télémètre, les séquences distinctes et les réponses HTTP sont trois quantités différentes. Une séquence qui saute ne prouve pas une perte réseau.

### Actionneurs

- `led.commanded_on` décrit l’ordre logique. La LED clignote hors connexion avec basculement toutes les 500 ms. Mouvement, appui ou émission en cours imposent l’allumage. Connectée et au repos, elle est éteinte. Une émission courte peut passer entre deux interrogations.
- `ir.armed`, `busy`, `fault` sont des booléens. `submitted` et `completed_local` comptent les soumissions acceptées et les fins locales du périphérique RMT. **`received` vaut toujours null**. L’appareil récepteur doit être observé indépendamment.
- Uniquement pour un essai autorisé sur appareil identifié, série locale 115200 bauds, lignes LF ou CRLF. `ARM IR` ouvre une fenêtre de cinq secondes pour une seule ligne `NEC AA CC` avec adresse et commande de deux chiffres hexadécimaux majuscules. Aucun code cible prédéfini. NEC standard 8 bits uniquement, octets complémentés, sans répétition. Toute commande non conforme consomme l’armement. Un défaut RMT bloque les envois jusqu’au redémarrage. Le délai de surveillance est de 250 ms.
- Le diagnostic des capacités expose le profil PIR, la broche, l’activation du témoin et l’armement courant de l’IR. Il ne prouve ni le raccordement ni le résultat physique.

## Adaptation requise de M046.1

M046 contrôle strictement la version 1.0, dev.1 et deux objets. Il doit donc refuser M092. Introduire un profil séparé 1.1/dev.2 dans le décodeur PC, imposer les trois identifiants uniques et le champ propre au PIR, préserver les null et l’état initial. Propager le dernier changement, les transitions et la fraîcheur au stockage et aux routes. Prévoir une extension de persistance si cet horodatage doit survivre au processus. Séparer les agrégats des deux entrées binaires de même unité. Conserver la déduplication par carte, démarrage, capteur, époque et séquence. Traiter le diagnostic des sorties séparément. Rejouer les profils historiques et nouveaux avant activation. M046 n’a pas été modifiée.

## Complément M092-A · LG 49LF5400-ZB et NEC

Le [manuel répertorié pour le 49LF5400-ZB, page 38](https://www.manualslib.com/manual/3230258/Lg-49lf5400-Zb.html?page=38) associe Volume + à 02 et Marche/Arrêt à 08. Il s’agit de codes de touches, sans garantie du signal IR de chaque variante. Le [répertoire de trames LG](https://gist.github.com/francis2110/8f69843dd57ae07dce80) corrobore les représentations historiques ci-dessous. Le téléviseur de l’opérateur reste à tester.

| Fonction | Adresse et commande NEC logiques | Brut IRremote 4.4.1, bit 0 envoyé en premier | Bits chronologiques affichés MSB en tête |
|---|---|---|---|
| Volume +, candidat | 04 et 02 | FD02FB04 | 20DF40BF |
| Marche/Arrêt, à exclure de l’essai | 04 et 08 | F708FB04 | 20DF10EF |
| Ancien couple passé littéralement à sendNEC | 20DF et 10 | EF1020DF | FB0408F7 |

Le couple 20DF et 10 mélange deux conventions. L’adresse NEC courte 04 et son complément FB produisent 20 puis DF à l’affichage chronologique. Les octets de Volume + sont 04 FB 02 FD, transmis bit faible en premier. La valeur 20DF passée directement comme adresse à la [fonction IRremote 4.4.1](https://github.com/Arduino-IRremote/Arduino-IRremote/blob/v4.4.1/src/ir_NEC.hpp) est au contraire traitée comme adresse longue. Le gestionnaire série M092 rejette les adresses de quatre chiffres.

Équivalent logiciel de Volume + dans IRremote, `IrSender.sendNEC(0x04, 0x02, 0)`. Le firmware utilise son propre émetteur RMT à 38 kHz. Valeur candidate de la ligne NEC après armement local, `NEC 04 02`. Aucune commande automatique. Ne pas utiliser de commande de mise sous tension comme essai.

Vérification sur cible différée. Si la télécommande d’origine et un récepteur de mesure sont disponibles, comparer d’abord la capture de Volume +. Le module 101020026 est seulement émetteur. Pour l’essai autorisé, relever le niveau initial faible sur le téléviseur allumé, faire un essai unique sans répétition et observer séparément l’affichage du volume et le compteur local. En l’absence de réaction, vérifier le protocole et le matériel avant toute autre tentative. Aucune réception physique M092 démontrée.
