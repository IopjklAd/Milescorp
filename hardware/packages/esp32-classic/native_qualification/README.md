# Qualification native du firmware ESP32 classique

Depuis ce dossier, lancer la campagne complète sous PowerShell avec les outils déjà installés.

~~~powershell
.\run_qualification.ps1 -Firmware ..\MILES_FIRMWARE
~~~

Ajouter `-NativeOnly` pour rejouer uniquement les campagnes natives. Les paramètres `-Firmware`, `-OutputRoot`, `-GccBin`, `-Python`, `-ArduinoCli`, `-ArduinoData`, `-ArduinoUser` et `-ArduinoConfig` permettent de changer les chemins. `-OutputRoot` doit désigner un dossier existant et accessible en écriture. Choisir un chemin de sortie court si la chaîne ESP32 atteint la limite de chemins Windows.

Par défaut, le lanceur détecte Python dans le PATH et utilise les répertoires Arduino du profil courant. Fournir les chemins explicites si l’installation diffère.

Chaque exécution crée un dossier neuf. Les journaux, les codes de sortie, les empreintes des copies et les résultats GCOV sont conservés dans ce dossier. Le build cible `esp32:esp32:esp32` avec la configuration Wi-Fi d’exemple. Les opérations matérielles restent hors de la campagne.

| Banc | Sources et frontière simulée |
| --- | --- |
| JSON | Helpers de production et double Arduino String |
| spec | Spécifications historiques indépendantes des sources de production |
| button | Gestionnaire bouton et doubles GPIO/horloge |
| manager | Gestionnaire VL53 et doubles du pilote, du bus et de l’horloge |
| pilot | Pilote MILES et double PWFusion |
| transport | Rejeu du banc historique 88.11 avec les fichiers PWFusion et plateforme ST actuels |
| extended | PWFusion et plateforme ST actuels, en-têtes ST réels et doubles ST, bus et horloge contrôlables |
| http | Serveur HTTP, helpers JSON et gestionnaire Wi-Fi réels, doubles WebServer, Wi-Fi et ESP |
| peripherals | Gestionnaires IR, LED et PIR réels, doubles RMT, port série, GPIO et horloge |
| integration | Sketch réel, gestionnaires, pilote, wrapper et plateforme ST. Frontières simulées pour le cœur ST, Wire, le réseau, le GPIO, l’horloge, le périphérique RMT et le port série |

Les deux bancs de transport se recoupent sur plusieurs invariants. Les taux GCOV doivent être extraits par fichier de production. Les rapports du banc portant sur les callbacks HTTP ne couvrent pas les sockets ni le parseur du serveur WebServer de l’ESP32.

Les preuves binaires, les fichiers de couverture et les journaux restent dans le dossier d’exécution.

## M092-E · Profils de qualification

Le lanceur `run_qualification.ps1` et le constructeur `../hardware_qualification/build_private.ps1` acceptent `-XshutGpio 16` (par défaut) ou `-XshutGpio 25`. L’option facultative `-VolumeTest` sélectionne le [mode local du banc portable](../hardware_qualification/M092_HTTP.md). Sans elle, la commande IR reste limitée à la console série. Les deux options désignent des choix de compilation. Ne jamais les déduire du seul numéro de version dev.2.

Pour la variante du banc mobile, ajouter `-XshutGpio 25 -VolumeTest` aux paramètres de chaque lanceur. Le banc natif contrôle la sélection effective de la broche pour les niveaux bas et haut, la séquence volontaire, les états interdits et la trame Volume + sur double RMT. Le test d’intégration de la variante injecte aussi une commande série qui doit rester sans effet. Une commande réellement reçue par le téléviseur exige une observation physique.

## Non-régression du bouton · 15 décembre 2026

Le banc bouton contrôle GPIO5 avec rappel interne, la séquence de repos 52 à 65, une impulsion filtrée, les compteurs bruts et filtrés, un appui complet entre consultations, le niveau initial bas et le débordement temporel. Le test d’intégration vérifie le profil attendu, les compteurs et les temps de la télémétrie. Le rejeu distingue la télémétrie des 19 instantanés des trois capteurs. Les tests utilisent des doubles et ne certifient pas le câblage.

## M092-G · Sélection du bouton

Les deux lanceurs acceptent `-ButtonGpio 5` (par défaut) et `-ButtonGpio 26`. Pour le banc de comparaison utiliser `-ButtonGpio 26 -XshutGpio 25 -VolumeTest`. Le test du bouton vérifie la broche reçue par pinMode et digitalRead, avec une valeur attendue fournie par le lanceur. L’intégration vérifie la télémétrie du sketch. Les définitions non prévues sont rejetées à la compilation.

## M092-K · Appuis avec capteurs actifs

Le lanceur exécute aussi le sketch dans un nouveau processus avec `--combined`. La broche attendue est fournie au double Arduino par le lanceur. Le double rejette les lectures sur une broche inattendue, un mauvais mode du bouton et les écritures hors sortie. Trois cycles de deux secondes sont injectés après la stabilisation du PIR. Le premier se déroule au repos, le deuxième avec mouvement, le troisième pendant une défaillance I²C. Les six réponses capteurs sont conservées dans `integration/combined.txt` et vérifiées en plus des 19 instantanés initiaux.

Les profils P26 portable et P5 par défaut totalisent chacun 473 contrôles sur ce banc. Le pas de 50 ms, les niveaux électriques logiques imposés et les appels ST simulés ne reproduisent pas les conditions physiques de la carte.

## M092-Q · P26 à appui simple

Utiliser `-SinglePress -ButtonGpio 26 -XshutGpio 25` pour les tests natifs et la compilation privée. Le mode à geste long reste disponible avec `-VolumeTest` seul comme sélection IR. Les essais sur doubles couvrent les maintiens, le démarrage appuyé, les nouvelles pressions, les erreurs, le code NEC et trois cycles avec perturbations des autres capteurs. Voir [le profil local](../hardware_qualification/M092_HTTP.md).
