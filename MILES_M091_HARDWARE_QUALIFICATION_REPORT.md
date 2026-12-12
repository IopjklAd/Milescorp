# MILES — Qualification matérielle M091 et reprise M091.1

12 décembre 2026 · Branche `feature/miles-firmware-v0.1.0` · ESP32 classique · `0.1.0-dev.1`

## Verdict actuel · M091.1

**PARTIAL.** Le second binaire privé est vérifié sur l’ESP32 classique et son démarrage est observé. La connexion Wi-Fi et les huit routes répondent. Les huit routes présentent néanmoins deux en-têtes HTTP Content-Type identiques. Les validations des capteurs et de stabilité sont détaillées selon les observations disponibles.

La branche locale et distante correspondaient au commit de départ M091 `25b42db740d756a23ba28a1ae1c7dfcd515e4094`. Les deux documents M091 ont été comparés à leur contenu servi par GitHub au SHA de référence. La suite a porté sur la même carte ESP32-D0WD-V3 révision 3.1 avec flash 4 Mo et le même firmware source.

### Récupération et démarrage

Le binaire initial de 1 085 824 octets correspondait à son empreinte locale. Le premier contrôle de la zone applicative a détecté une empreinte différente. La liaison a interrompu les essais non segmentés à 115 200 bauds. Après passage en mode BOOT, la reprise segmentée à 57 600 bauds et la vérification indépendante de l’application ont réussi. Une fenêtre série de 12 secondes a observé un reset et la bannière MILES pour ce premier binaire.

La carte n’apparaissait pas sur le réseau de l’utilisateur avec la configuration initiale. Un fichier Wi-Fi local renseigné par l’utilisateur a alimenté une nouvelle compilation privée. Le code source est resté inchangé. Le build a renvoyé le code 0 et produit une application de 1 085 840 octets. Flash 1 085 683 / 1 310 720 octets. RAM statique 61 684 / 327 680 octets. L’empreinte était conforme avant transfert.

Les essais groupés sur le second binaire à 57 600 puis 38 400 bauds ont été interrompus par la liaison série. Les sorties ont confirmé deux, quatre et cinq écritures dans les trois essais. Ces nombres peuvent se recouper. La reprise bloc par bloc à 38 400 bauds a contrôlé les 45 blocs et obtenu 24 confirmations d’écriture. Les reprises ponctuelles sont consignées dans le journal local. La vérification indépendante de l’application entière a renvoyé le code 0. Le script de transfert a ensuite rencontré une collision de variable PowerShell lors du redémarrage. Un redémarrage séparé a permis d’observer un reset ROM et les bannières MILES et ESP32 classique en 12 secondes. Le contenu applicatif vérifié a été conservé.

### Résultats réseau et comportement sans capteurs

Une adresse IPv4 locale a été identifiée par correspondance avec l’observation du bootloader. L’identité annoncée par le firmware HTTP a aussi correspondu à celle de la carte. Les identifiants et l’adresse restent dans les preuves locales.

Un contrôle physique a mesuré HTTP 200 et deux en-têtes Content-Type identiques pour chacune des huit routes. Le collecteur strict a signalé un défaut de type de contenu. Pour poursuivre les mesures sans masquer le défaut, une copie locale du collecteur a accepté les en-têtes redondants dont le type correspondait au type attendu. Elle a contrôlé 64 réponses sur 16 secondes, sans échec, et a observé un uptime croissant sans changement de boot ID.

Sur les huit lectures physiques du cache sans capteurs, la distance était indisponible avec valeur et métadonnées nulles. Le bouton débranché donnait l’état électrique de repos 0 via le pull-up. Cette valeur ne prouve pas qu’un bouton physique est présent.

| Route | Réponses acceptées | Médiane (ms) | P95 (ms) | Maximum (ms) |
| --- | ---: | ---: | ---: | ---: |
| `/` | 8 | 214.69 | 2106.16 | 2106.16 |
| `/api/health` | 8 | 49.31 | 146.08 | 146.08 |
| `/api/status` | 8 | 67.88 | 129.63 | 129.63 |
| `/api/ping` | 8 | 47.97 | 81.71 | 81.71 |
| `/api/echo` | 8 | 64.18 | 106.54 | 106.54 |
| `/api/telemetry` | 8 | 54.32 | 352.05 | 352.05 |
| `/api/capabilities` | 8 | 61.0 | 92.07 | 92.07 |
| `/api/sensors` | 8 | 64.58 | 102.26 | 102.26 |

### Capteurs et stabilité

Les campagnes bouton seul, VL53L3CX seul et fonctionnement simultané restent à réaliser.

Campagne avec capteurs non terminée. Campagne sans capteurs · 1439 réponses contrôlées avec succès, 1 échecs, 1800.0 s et 0 redémarrage(s) inattendu(s) détecté(s). Fenêtre de 30 minutes atteinte.

### Latences de la campagne de 30 minutes

La campagne de 30 minutes sans capteurs a parcouru les huit routes sur 180 cycles. Le collecteur a accepté 1439 réponses sur 1440, avec 1 délai dépassé sur /api/health. Son code de sortie est 1. L’uptime a progressé et 0 redémarrage inattendu a été détecté. La distance est restée indisponible sur 180 lectures. Aucune intervention sur un capteur n’a été confirmée pendant cette fenêtre.

| Route | Réponses acceptées | Échecs | Médiane (ms) | P95 (ms) | Maximum (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `/` | 180 | 0 | 185.72 | 303.85 | 495.88 |
| `/api/health` | 179 | 1 | 50.31 | 73.91 | 513.4 |
| `/api/status` | 180 | 0 | 54.35 | 94.69 | 419.64 |
| `/api/ping` | 180 | 0 | 47.11 | 69.14 | 232.92 |
| `/api/echo` | 180 | 0 | 50.73 | 71.77 | 505.25 |
| `/api/telemetry` | 180 | 0 | 50.88 | 81.26 | 240.49 |
| `/api/capabilities` | 180 | 0 | 52.25 | 81.41 | 211.5 |
| `/api/sensors` | 180 | 0 | 54.36 | 83.35 | 523.91 |

### Défauts et risques résiduels

- Deux en-têtes Content-Type identiques sur chaque route. Les handlers du firmware fournissent explicitement cet en-tête et le serveur HTTP embarqué ajoute également son type de contenu. L’observation réseau a été conservée. Le firmware mesuré n’a pas été modifié.
- Liaison USB-série instable pendant les transferts prolongés. Les réécritures ont été bornées à l’application et le résultat final a été vérifié séparément.
- Le risque d’émission I²C partielle reste ouvert. Les résultats des 335 vérifications natives restent ceux de M090 et les huit tests synthétiques du collecteur restent ceux de M091.

## Verdict historique · M091

**PARTIAL.** Le matériel et le build privé ont été vérifiés. Le téléversement complet est bloqué avant la validation de l’image applicative.

La mission part du commit M090 `caae4401d12706dac018594e8114be2d6d219b28`, confirmé sur la branche locale et sur GitHub avant les travaux. Le firmware compilé correspond aux sources M090. Les 335 vérifications logicielles de référence restent celles de M090. Les huit contrôles locaux exécutés dans M091 portent sur les nouveaux scripts avec données synthétiques.

## Matériel et compilation privée

L’ESP32 classique a été identifié sur COM6 comme **ESP32-D0WD-V3, révision 3.1**, avec quartz de 40 MHz et mémoire flash détectée de 4 Mo. Le pont USB-UART CP210x utilise le pilote Silicon Laboratories 11.6.0.420. Le poste disposait d’une interface IPv4 avec passerelle. Cette dernière observation concerne le poste Windows.

Les premières sondes série n’ont pas identifié la puce en mode normal. La mise en mode BOOT effectuée par l’utilisateur a permis la lecture du modèle. L’utilisateur a confirmé que le bouton et le VL53L3CX étaient déconnectés et a autorisé le téléversement après identification. Il a choisi la deuxième configuration proposée. Cette configuration est restée dans le dossier local hors dépôt.

Arduino CLI 1.6.0 et le core ESP32 4.0.0 ont produit un build propre, code 0. Le binaire de 1 085 824 octets occupe 1 085 663 / 1 310 720 octets de Flash et 61 684 / 327 680 octets de RAM statique. Les deux partitions d’application disposent chacune de 1 310 720 octets. L’empreinte SHA-256 du binaire privé a été contrôlée localement avant l’écriture.

## Téléversement et démarrage

La première tentative a vérifié le bootloader, les partitions et les données de sélection OTA. L’écriture de l’application a été interrompue (esptool, code 2). Un premier essai de reprise a échoué avant l’écriture en raison de la reconnexion au bootloader. L’application reste à téléverser. Une nouvelle mise en mode BOOT a été demandée. Aucun transfert n’a démarré lors de cette tentative de reprise.

Le démarrage du firmware M091 et les journaux série de l’application restent à vérifier.

## Contrôles sur la carte

| Phase | Résultat observé |
| --- | --- |
| C · Wi-Fi, routes et état sans capteurs | Non exécutée. Présence de la carte sur le Wi-Fi et IPv4 du firmware non établies. |
| D · Bouton | Non exécutée. Le bouton était déconnecté à la demande du test sans capteurs. |
| E · VL53L3CX | Non exécutée. Le VL53L3CX était déconnecté. Aucune mesure, aucun statut ST ni distance de référence observés. |
| F · Reprise et stabilité | Non exécutée. Les essais de reprise et l’observation de stabilité sur 30 minutes restent à réaliser. |

Aucune requête HTTP réelle ni latence mesurée. Tests synthétiques du nouveau banc · 8 réussis, 0 échec. Contrôles fonctionnels matériels · 0 réussi, 0 échoué, aucun exécuté. Transfert de l’image applicative · 1 échec, et 1 tentative de reprise stoppée au précontrôle.

## Défauts, corrections et limites

La liaison série s’est interrompue pendant l’opération d’écriture de l’application. La cause exacte est indéterminée. La prochaine intervention doit reprendre l’image applicative à son adresse de partition après passage en mode BOOT. Aucun changement fonctionnel du firmware n’a été apporté.

Le risque de transmission I²C partielle reste ouvert. La reproductibilité binaire n’a pas été étudiée dans M091. La portée du verdict porte uniquement sur les observations ci-dessus.

[Preuves expurgées](MILES_M091_EVIDENCE.md) · [Scripts réutilisables](hardware/packages/esp32-classic/hardware_qualification/README.md) · [Rapport M090](MILES_M090_PUBLICATION_REPORT.md)
