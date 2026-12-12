# MILES — Rapport de qualification logicielle

12 décembre 2026 · Reprise 88.12 · ESP32 classique · `0.1.0-dev.1`

## 1. Résumé exécutif

**PASS dans le périmètre logiciel testé.** Correctif ST 88.11 intégré et rejoué. Les neuf campagnes natives ont passé leurs vérifications, dont huit bancs exécutant au moins un fichier de production et une spécification historique indépendante. Le serveur réel a passé 99 vérifications et le parcours du sketch réel 12. Le build ESP32 propre a abouti. Le rejeu du lanceur installé a également terminé avec un build propre.

La portée du verdict couvre les règles testées en simulation et la compilation pour `esp32:esp32:esp32`. Les effets I²C sur le capteur, le réseau TCP/IP réel et le déploiement matériel restent à qualifier.

## 2. État de départ et état final

- Worktree firmware classique dédié. Branche `feature/miles-firmware-v0.1.0`, HEAD `dfa42d23aa77b4232a160078de26ea6db92d537c` au départ et à la clôture.
- Onze fichiers déjà modifiés au départ sous `MILES_FIRMWARE/` — `button_manager.cpp`, `contracts/json_contract.md`, `hardware_config.h`, `http_server.cpp`, `sensor_types.h`, `vl53l3cx_manager.cpp/.h`, `vl53l3cx_pilot.cpp/.h` et `src/miles_vl53/PWFusion_VL53L3C.cpp/.h`.
- Quatre sources touchées par cette mission. Deux faisaient déjà partie des travaux locaux. Les sauvegardes avant intégration et leurs empreintes ont été prises avant la copie. Le diff final compte treize fichiers suivis modifiés, plus le dossier `hardware/packages/esp32-classic/native_qualification/` et ce rapport.
- GCC UCRT64 16.2.0, GCOV 16.2.0, Python 3.13.14, Arduino CLI 1.6.0, core ESP32 4.0.0. IRremote 4.4.1 est présent dans l’installation. La configuration compilée utilise `wifi_config.example.h`. La comparaison du premier instantané compilé au worktree a confirmé 97 fichiers identiques par SHA-256.
- Les répertoires temporaires historiques des quatre bancs demandés étaient présents. Les 34 vérifications 88.11 ont été rejouées d’abord avec la copie corrigée d’origine. Les empreintes de départ du wrapper, de la plateforme ST, du pilote et des en-têtes associés correspondent au transfert.

| Source modifiée | SHA-256 avant | SHA-256 après |
| --- | --- | --- |
| json_helpers.cpp | 8341BEFA929AF2A824AB204D0E766C6A0E2A60A869F8D51352D062080CFAA59C | 428D01164086EAC95106438C281A7E0F7884B2A09161DF6707AA2ECB7D0C1C43 |
| src/miles_vl53/PWFusion_VL53L3C.cpp | 60A5952A5E7599A447862D2CB5FB47AF78A396B2456566D56C374EC69707D484 | 035D2D887A82C5F3D57051B3C0843E7118D7CE51152E81DA21AD8091B3B4A002 |
| src/miles_vl53/PWFusion_VL53L3C.h | C48EEFA531D6473F495C8107307276BAF5449BBD9BEFF700810007C676EEFCC1 | 5B40ABD672F0340CA8654F5180095C8B1ED315D630439729D72DCCAF4A021150 |
| src/miles_vl53/vl53lx_platform.cpp | 952D13719BD2FF65220F87403EE85469AEB0AF997D10DE9711E04CD1B2271956 | E3367D21DCD33F3B098716A4D4F90B9E0348BED12D5F1BA6ABAB535DCF328732 |

SHA-256 de la plateforme intermédiaire validée à 88.11 et rejouée telle quelle avant les changements de temporisation — `A96CA39220A11A1360234FC04E180BA7E7C68AA43F20AE9140F6E99C121D99B9`.

## 3. Journal des opérations et preuves

| Phase | Opérations et résultats |
| --- | --- |
| 88.12-A | `git --no-optional-locks status --short --branch`, `git rev-parse HEAD`, `git diff --stat` et `git diff --check`. Inventaire des outils et des tests historiques. Compilation du banc historique avec `g++ -std=c++17 -Wall -Wextra --coverage -I.`, exécutable 34/34, GCOV `-b -c`, codes 0. |
| 88.12-B/C | Compilation du wrapper et de la plateforme réels avec les en-têtes ST d’origine et des doubles contrôlables. Avant corrections additionnelles, 56 réussites et 6 échecs attendus, code 1. Après corrections, 63/63. Lecture du core `Wire.h/.cpp` 4.0.0 et recherche des appelants ST des stubs Comms/GPIO. |
| 88.12-D | Intégration de quatre sources après sauvegarde et vérification. La première écriture sous sandbox a été refusée. L’accès ciblé au worktree a été accordé. `git diff --check` a renvoyé 0 avec des avertissements de fins de ligne LF/CRLF. |
| 88.13 | Compilation du serveur HTTP, du Wi-Fi et des helpers. Avant correction, 91 réussites et 12 assertions échouées correspondant à quatre entrées JSON invalides, code 1 du parseur. Après correction, 99/99, code 0. |
| 88.14 | Compilation de `setup()` et `loop()` du vrai sketch avec les vrais gestionnaires, pilote, wrapper et plateforme. Une erreur de chemin d’en-tête dans le banc a été corrigée. Le résultat final est de 12/12, code 0. |
| 89 | Installation des 30 fichiers de la campagne native à côté du sketch. Rejeu natif depuis le worktree dans un répertoire vierge, code 0. Rejeu de bout en bout depuis le lanceur installé, neuf bancs et compilation propre, code 0. |

Les [preuves expurgées](MILES_QUALIFICATION_EVIDENCE.md) regroupent les résultats, les empreintes de compilation et les références de couverture. Les journaux détaillés et les dossiers de compilation ont été conservés localement.

## 4. Registre des défauts

| ID | Défaut reproduit | Correction et vérification |
| --- | --- | --- |
| Q-01 | `VL53LX_RdByte/RdWord/RdDWord` écrasaient la destination en cas d’erreur. Échecs historiques 22–24 au transfert. | Intégration du correctif 88.11 vérifié par empreinte. Les résultats restent inchangés si `ReadMulti` échoue. Les pointeurs nuls renvoient `INVALID_PARAMS` avant tout appel I²C. Rejeu historique exact 34/34 et régression 34/34 sur les sources finales. |
| Q-02 | Le wrapper pouvait appeler ST avant `beginChecked` et conservait le bus après un échec au reset, au boot ou à `DataInit`. | Initialisation explicite des membres, retrait du bus après échec et contrôles sur les méthodes publiques. Quatre échecs reproduits avant correction. Les cas vérifiés repassent, et le démarrage suivant fonctionne. |
| Q-03 | Les délais négatifs de `WaitUs/WaitMs` étaient transmis aux API Arduino qui prennent une durée non signée. Les lectures des compteurs microseconde déréférençaient leur sortie sans contrôle de nullité. | Rejet des durées négatives et sorties de timer nulles. Deux assertions du banc avant correction échouaient pour les délais négatifs. Les cas positifs, le débordement, la fréquence et les sorties nulles passent après correction. |
| Q-04 | `/api/echo` renvoyait HTTP 200 pour des objets contenant une séquence d’échappement inconnue, un entier avec zéro initial ou un séparateur blanc non JSON. Le corps résultant échouait au parseur strict. | Le helper limite les échappements, les zéros initiaux et les espaces JSON à la grammaire attendue. Les quatre cas reproduits renvoient HTTP 400 et un objet d’erreur valide. Le format des succès et les limites de corps restent conformes aux tests. |

Pour un résultat VL53 sans cible ou en erreur, le wrapper conserve la convention existante. Il remet le nombre de cibles à zéro en conservant les emplacements du tableau. Les bancs vérifient le nombre de cibles excessif, la valeur native du statut et les conversions ST en virgule fixe.

## 5. Résultats finaux des tests

| Banc | Réussies / échouées | Source et frontière |
| --- | --- | --- |
| Helpers JSON | 16 / 0 | Helpers réels et double Arduino String |
| Spécification indépendante | 17 / 0 | Logique historique indépendante |
| Bouton | 10 / 0 | Gestionnaire réel, GPIO et horloge simulés |
| Gestionnaire VL53 | 42 / 0 | Gestionnaire réel, pilote et I²C simulés |
| Pilote MILES | 42 / 0 | Pilote réel, PWFusion simulé |
| Transport historique | 34 / 0 | Wrapper et plateforme réels, doubles historiques ST et I²C |
| Transport étendu | 63 / 0 | Wrapper et plateforme réels, en-têtes ST réels et doubles contrôlables ST, bus et horloge |
| HTTP | 99 / 0 | Serveur, Wi-Fi et helpers réels, doubles ESP/WebServer/Wi-Fi et parseur Python |
| Parcours capteurs → HTTP | 12 / 0 | Sketch réel, gestionnaires, pilote et plateforme réels, doubles bus, bibliothèque ST centrale, GPIO, réseau, horloge et actionneurs |

Chaque banc final a renvoyé le code 0. Les résultats sont donnés par campagne, car les bancs de transport et d’intégration couvrent plusieurs invariants communs. Les essais avant correction et les rejeux ne sont pas cumulés ici.

## 6. Couverture GCOV

Les colonnes indiquent les lignes couvertes, les branches atteintes, les issues prises au moins une fois et les appels exécutés. Les dénominateurs proviennent de GCOV pour chaque fichier de production. Les lignes des doubles et de la bibliothèque standard sont exclues. GCC peut compter des branches et appels implicites, notamment ceux de la gestion des exceptions C++ dans les handlers HTTP.

| Banc | Fichier de production | Lignes | Branches atteintes | Issues prises | Appels |
| --- | --- | ---: | ---: | ---: | ---: |
| json | json_helpers.cpp | 71/124 | 174/324 | 117/324 | 44/81 |
| button | button_manager.cpp | 37/37 | 12/12 | 12/12 | 14/14 |
| manager | vl53l3cx_manager.cpp | 179/187 | 112/112 | 94/112 | 72/74 |
| pilot | vl53l3cx_pilot.cpp | 95/95 | 40/40 | 38/40 | 20/20 |
| transport | PWFusion_VL53L3C.cpp | 43/110 | 58/94 | 41/94 | 16/27 |
| transport | vl53lx_platform.cpp | 41/133 | 30/60 | 24/60 | 5/17 |
| extended | PWFusion_VL53L3C.cpp | 101/111 | 104/104 | 83/104 | 26/27 |
| extended | vl53lx_platform.cpp | 80/133 | 48/60 | 38/60 | 15/17 |
| http | http_server.cpp | 282/286 | 1212/1234 | 637/1234 | 895/1208 |
| http | wifi_manager.cpp | 59/62 | 44/48 | 27/48 | 56/66 |
| http | json_helpers.cpp | 110/124 | 280/340 | 175/340 | 71/105 |

PWFusion comporte des contrôles avant initialisation dont seul le démarrage a été directement reproduit avant correction. Les chemins de retour relatifs aux autres méthodes restent partiellement couverts. Le banc historique couvre les lectures 16/32 bits que le banc étendu ne répète pas. La recherche d’appels n’a trouvé aucune utilisation des stubs Comms/GPIO ou d’interruption dans les unités ST compilées. Le banc HTTP n’a pas exercé le texte d’erreur du bouton ni le repli du modèle de puce. Le sketch intégré est vérifié sur scénario, avec couverture détaillée dans les bancs dédiés.

## 7. Build ESP32

Les builds de qualification utilisent la commande équivalente à celle-ci. Les chemins et codes exacts figurent dans les journaux joints.

~~~powershell
arduino-cli --config-file <configuration-locale> compile --fqbn esp32:esp32:esp32 --clean --build-path <objets> --output-dir <sortie> <sketch>
~~~

Les deux premières tentatives ont renvoyé 1. La première résolvait `Arduino15` dans le profil du sandbox et n’a pas trouvé le core local. La seconde a trouvé le core 4.0.0 après sélection des répertoires installés, mais Windows a bloqué le lancement du compilateur Xtensa avec l’erreur 623. L’exécution ciblée autorisée avec les outils déjà installés a ensuite renvoyé 0.

| Exécution | Code | Flash en octets | RAM statique en octets | Image en octets | SHA-256 applicatif |
| --- | ---: | ---: | ---: | ---: | --- |
| Build propre après autorisation ciblée | 0 | 1085683 / 1310720 | 61684 / 327680 | 1085840 | `15DA82DFA41BE60BEA41435B10177AA773C04555DE07E0297045C816F02B751E` |
| Rejeu complet du lanceur installé | 0 | 1085683 / 1310720 | 61684 / 327680 | 1085840 | `CDAF3E724FB68E3E7A53AD28F94431E9763D27FB99937781246D344049C45178` |

Les empreintes du bootloader, des partitions, du binaire fusionné, de l’ELF et de la map figurent dans les manifestes joints. Le binaire applicatif vérifié est `MILES_FIRMWARE.ino.bin`. Il provient du rejeu complet. Les 97 entrées de compilation et les tailles concordent, mais les SHA-256 applicatifs diffèrent. La reproductibilité bit à bit n’est pas établie.

## 8. Contrat HTTP et limites

Les handlers de `GET /`, `/api/health`, `/api/status`, `/api/ping`, `/api/telemetry`, `/api/capabilities`, `/api/sensors` et `POST /api/echo` ont été exercés via leurs enregistrements de routes. Les requêtes sur route inconnue et méthode incorrecte ont déclenché le 404. Le banc a vérifié le statut, le type et l’en-tête de contenu et a soumis les réponses JSON à Python avec refus de NaN, Infinity et doublons de clés.

Pour les capteurs, le banc couvre les valeurs numériques fraîches, les métadonnées nullables, l’absence du statut distance sur le bouton, le seuil exact de 5 000 ms, le débordement millis, les lectures de cache répétées, l’identité et le boot ID. Le scénario intégré vérifie la perte et le retour du capteur après l’intervalle de reprise et la publication périodique du bouton. Les réponses proviennent des caches du firmware, comme dans la boucle réelle. Les sockets, le parseur réseau WebServer, les délais de traitement et le matériel restent hors du banc.

## 9. Risques résiduels et conditions de suite

- **Écriture I²C courte.** Le banc distingue le tampon et la transaction demandée au bus. Il reproduit la transmission d’un préfixe incomplet après un retour court. Dans le core ESP32 4.0.0, `endTransmission(true)` appelle `i2cWrite` et libère le verrou sur le chemin normal. `endTransmission(false)` conserve le verrou jusqu’au chemin de lecture. L’API publique n’expose pas d’annulation sûre dans ce cas. Le contrôle 254/256 octets et le buffer configuré à 256 réduisent le risque de dépassement en usage normal. Le comportement en panne de bus ou de buffer reste un risque ouvert.
- **Temporisation.** L’intervalle de polling est borné par le temps restant dans le banc. Une transaction ST/I²C synchrone peut prendre du temps au-delà de l’échéance testée.
- **Portée du réseau et du matériel.** Le cœur ST renvoie des mesures et états simulés dans les bancs. Une validation physique est nécessaire avant une conclusion sur le capteur, l’endurance, la latence et la chaîne PC. Publication Git et intervention matérielle nécessitent un accord distinct.
- **Secrets historiques.** Le build utilise la configuration d’exemple et écarte `wifi_config.h`. L’audit de l’historique est documenté dans le [rapport M090](MILES_M090_PUBLICATION_REPORT.md). Les traces ne contiennent que des données de test factices pour les réponses réseau.

## 10. Vérification finale du périmètre

Les opérations d’écriture dans le dépôt ont porté sur les quatre sources listées, le banc de tests du firmware classique et ce rapport. Les onze modifications initiales ont été conservées. Les changements sur PWFusion s’ajoutent aux modifications locales sauvegardées. Les contrôles Git sont restés des inspections. Aucun ajout à l’index, commit, push, merge, changement de branche, téléversement ESP32, accès au port série ou manipulation de capteur n’a été réalisé. Les chantiers ESP32-S3, API PC et ISO Debian, ainsi que le dépôt principal et les travaux de Stan, sont restés hors des écritures de cette mission.
