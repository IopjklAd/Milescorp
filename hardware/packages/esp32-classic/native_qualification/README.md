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
