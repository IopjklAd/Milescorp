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

- `led.commanded_on` décrit l’ordre logique. La LED clignote hors connexion avec basculement toutes les 500 ms. Depuis M092-O, un appui ou une émission en cours impose l’allumage. Le mouvement reste publié dans les capteurs sans commander la LED. En ligne, bouton relâché et hors émission, elle reste éteinte. Une émission courte peut passer entre deux interrogations.
- `ir.armed`, `busy`, `fault` sont des booléens. `submitted` et `completed_local` comptent les soumissions acceptées et les fins locales du périphérique RMT. **`received` vaut toujours null**. L’appareil récepteur doit être observé indépendamment.
- Profil série par défaut uniquement. Pour un essai autorisé sur appareil identifié, série locale 115200 bauds, lignes LF ou CRLF. `ARM IR` ouvre une fenêtre de cinq secondes pour une seule ligne `NEC AA CC` avec adresse et commande de deux chiffres hexadécimaux majuscules. Aucun code cible prédéfini. NEC standard 8 bits uniquement, octets complémentés, sans répétition. Toute commande non conforme consomme l’armement. Un défaut RMT bloque les envois jusqu’au redémarrage. Le délai de surveillance est de 250 ms.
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

## M092-E · Profil portable à usage unique

Le profil par défaut utilise toujours la console série. La variante portable sélectionnée avec `-VolumeTest` à la construction appelle uniquement le gestionnaire du bouton. Elle ne lit aucune commande IR sur la console. Il n’existe aucune route de commande. Le schéma 1.1 reste inchangé. Le bandeau série de démarrage indique la broche XSHUT et, si activé, le mode portable. Les compteurs de diagnostic ne confirment pas la réception sur le LG.

1. Attendre la connexion Wi-Fi et laisser le bouton externe relâché au moins 2 s. Un bouton maintenu au démarrage ne suffit pas.
2. Sur autorisation d’essai, maintenir ce bouton de 4 s incluses à moins de 8 s, puis relâcher. La sortie logique `armed` passe à vrai.
3. Attendre au moins 500 ms et moins de 5 s, puis faire un appui de 150 ms incluses à moins de 2 s. Le relâchement final soumet au maximum une trame NEC Volume + (04, 02) par démarrage. Aucun autre code accessible par ce geste.
4. Si le réseau est perdu, si le bouton est indisponible ou périmé, ou si les délais expirent, l’armement est annulé. Une tentative d’envoi consomme l’essai même si RMT renvoie une erreur. Aucun envoi au redémarrage. Un redémarrage réinitialise le droit à un nouveau geste complet.

Les durées concernent le niveau filtré. La LED indique la commande locale et ne confirme pas la réception IR. Comparer les compteurs avant et après le geste et observer le téléviseur séparément. Le mode portable est réservé au banc, avec surveillance de l’opérateur.

## Diagnostic du bouton · 15 décembre 2026

Le build instrumenté conserve les neuf routes et le schéma capteurs 1.1. Il complète `/api/telemetry` avec `button_diag`. Son absence sur les builds dev.2 précédents est normale. Un numéro de version seul ne distingue pas ces constructions.

| Champ | Sens |
|---|---|
| `gpio`, `xshut_gpio`, `volume_test` | Broches et mode réellement compilés |
| `raw_level` | Dernier niveau échantillonné, 1 au repos et 0 quand le contact met la broche sélectionnée à la masse |
| `stable_pressed` | Dernier état filtré, 1 pour appuyé, 0 pour relâché, null avant validation |
| `samples`, `sampled_at_ms`, `max_gap_ms` | Nombre de lectures, instant de la dernière et plus grand intervalle entre deux lectures, en ms pour les temps |
| `raw_edges` | Nombre de changements bruts vus par la boucle |
| `presses`, `releases` | Transitions confirmées après filtrage, sans compter les répétitions périodiques ni le niveau initial |

Les compteurs sont réinitialisés à chaque démarrage et utilisent des entiers non signés sur 32 bits. Comparer les compteurs avant et après le geste dans la même session de démarrage. Aucun historique de contacts entre deux passages de boucle n’est accessible. L’écart maximal est cumulatif.

- Si `samples` avance et que le niveau reste haut sans front pendant un appui maintenu, vérifier le chemin de la broche sélectionnée, le contact et la masse hors tension. Un contact ouvert ne peut pas être distingué du repos par le rappel interne.
- Si des fronts bruts apparaissent sans appui confirmé, vérifier la durée et les rebonds. Le filtre demande 50 ms de stabilité observée.
- Si `presses` et `releases` augmentent entre deux réponses au repos, l’appui a été enregistré par le firmware. Consulter séparément les conditions d’armement du mode portable.

Pour un essai du bouton seul, faire des appuis de 2 s maximum séparés de 3 s. Éviter la séquence longue tant que la cible IR n’est pas préparée.

## M092-G · Broche du bouton

Le profil de comparaison utilise le bouton sur GPIO26 et XSHUT sur GPIO25. Le profil de bouton par défaut reste GPIO5. Vérifier `button_gpio` sur `/api/capabilities` et `button_diag.gpio` sur `/api/telemetry` avant tout essai. Les deux valeurs doivent correspondre à la broche du montage. Le collecteur commun accepte les deux entiers 5 et 26 pour le diagnostic. Le contrôle de terrain de M092-G exige explicitement 26, XSHUT 25 et le mode portable. Les unités, le filtrage, les compteurs et les routes sont inchangés.

## M092-P · Résultat du 17 décembre 2026

Le profil portable P26 a compté une soumission et une fin locale du périphérique RMT. Aucune réaction du LG observée par l’opérateur. Le code Volume + reste candidat. Le champ received conserve sa valeur nulle. Voir les [preuves de l’essai](../../../../MILES_M092_EVIDENCE.md).

## M092-Q · Profil local à appui simple

Option explicite `-SinglePress -ButtonGpio 26 -XshutGpio 25`. Ce profil remplace le geste long puis court du mode portable. Au démarrage, attendre un état relâché stable. Chaque nouvel appui filtré à 50 ms soumet une seule trame NEC Volume + (04, 02) sur P4, sans répétition. Relâcher complètement avant de réappuyer. Un maintien, un démarrage appuyé et une publication périodique ne déclenchent aucune répétition.

La commande fonctionne même sans Wi-Fi, PIR ou télémètre. Ne pas transporter le montage sous tension avec le bouton exposé. Aucune commande réseau ou série. Un appui survenu pendant une émission en cours est ignoré sans mise en attente. Un défaut RMT bloque les envois. Après une lecture invalide ou périmée, un relâchement est requis. Des contacts intermittents qui simulent plusieurs cycles filtrés peuvent produire plusieurs commandes.

Le champ volume_test vaut vrai pour les deux variantes portables. Identifier le profil par le bandeau série M092-Q ou les options du binaire vérifié. Le champ armed reste faux en mode direct. Comparer submitted et completed_local avant et après le geste. Seul l’affichage du téléviseur permet de confirmer l’effet attendu.
