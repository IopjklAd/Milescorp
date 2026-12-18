# MILES · Compte rendu de qualification M092

**13–18 décembre 2026 · ESP32 classique · 0.1.0-dev.2 · Verdict global PARTIAL**

**La LG 49LF5400-ZB a réagi à Volume +.** Avec le profil à appui simple, l’opérateur a effectué 12 appuis et vu le volume passer de 0 à 12. Le bouton a produit 12 cycles filtrés, l’ESP32 a soumis 12 commandes et en a terminé 12 localement. Le contrôle de stabilité sur le montage complet reste en échec. La version reste en développement.

[Journal de qualification](MILES_M092_QUALIFICATION_REPORT.md) · [Preuves et mesures](MILES_M092_EVIDENCE.md) · [Brochage](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) · [Contrat HTTP et modes IR](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md)

## 1. Matériel et périmètre

ESP32-D0WD-V3 révision 3.1, flash de 4 Mo, interface CP210x sur COM6. Carte de développement à 38 broches et USB-C, référence commerciale et marge du régulateur non établies. La dernière image est compilée avec les options `-SinglePress -ButtonGpio 26 -XshutGpio 25`. Les dernières validations TV ont utilisé le bouton et le Grove IR seuls sur BreadVolt.

| Élément | Raccordement du profil installé | Conclusion |
|---|---|---|
| Bouton R1381B | P26 vers GND, rappel interne, actif bas | PASS sur les dernières séries. Incidents antérieurs conservés |
| DFRobot SEN0378 VL53L3CX | SDA P22, SCL P21, XSHUT P25, 3V3 carte | Acquisition et masquage des invalides observés. Exactitude PARTIAL |
| PIR Grove 101020793 | SIG P27, 3V3 BreadVolt sur le dernier banc complet | Détection et retour au repos observés. Pas de détection fiable du débranchement |
| LED verte | P13, 220 Ω en série | Réaction vérifiée en M092-O, puis panne signalée. Remplacement et contrôle en attente |
| Grove IR 101020026 | TX P4, 3V3 fixe BreadVolt | PASS pour Volume + sur la LG testée |
| Alimentation mobile | USB-A BreadVolt vers USB-C ESP32 | Batterie épuisée pendant la campagne longue. Autonomie non caractérisée |

Masses communes, sorties 3V3 séparées. Modifications uniquement hors tension. Capteur sonore exclu. Aucun changement de l’API PC, de l’ISO Debian ou de l’ESP32-S3. L’essai utilise le collecteur Windows indépendant de M046.

## 2. Déroulement et corrections

| Étapes | Constats et décisions |
|---|---|
| A–B | Audit des broches, des alimentations et du protocole. Intégration du PIR, de la LED et de la sortie IR asynchrone. Contrat 1.1 à trois entrées et neuf routes. |
| C–D | Première installation vérifiée. Mesures sur cibles, 3 appuis, 15 cycles PIR complets et récupération Wi-Fi après blocage individuel. |
| E–H | XSHUT déplacé de P16 à P25 par prudence sur la carte porteuse inconnue. Diagnostic des niveaux bruts, rebonds et cycles. Comparaison de P5 avec P26. |
| I–N | Essais bouton seul, avec les capteurs, sans télémètre, sans PIR, sans LED, avec résistance, maintien au démarrage et reset. Des séries sans transition brute et une série de quatre cycles pour trois gestes ont coexisté avec des séries correctes. Aucune panne permanente de P5 ou P26 établie. |
| O | Après correction du câblage de P15 à P13, contrôle de la LED. Firmware modifié pour supprimer l’allumage sur mouvement. Avec PIR actif et bouton relâché, 224 commandes allumées avant modification et 250 commandes éteintes après. Quatre cycles bouton confirmés et réaction visuelle de la LED. |
| P | Première commande locale à double geste, sans effet visible sur la LG. Éclair IR vu à la caméra sur banc complet. LED signalée inopérante, redémarrage inattendu et perte de contact en fin de batterie. |
| Q–R | Profil à appui simple, compilation et installation vérifiées, essais bouton, caméra puis LG. Douze commandes Volume + confirmées par la variation du volume. |

Le filtrage du bouton exige 50 ms de stabilité observée. Le firmware attend un relâchement après démarrage et entre deux commandes. Un maintien ne répète pas la trame. Un appui pendant une émission en cours est ignoré. Une entrée invalide ou périmée ne déclenche pas d’envoi. Le profil fonctionne hors Wi-Fi. Une commande réseau ou série ne déclenche pas le mode direct.

## 3. Mesures physiques

### Télémètre

M092-D a fourni 612 réponses valides sur 617. Les cinq invalides ont été masquées. Les séries suivantes proviennent des fenêtres choisies après observation avec des repères approximatifs à la règle. Les publications répétées ont été dédupliquées.

| Repère | Publications | Min / médiane / max (mm) | Écart type (mm) | Médiane moins repère (mm) |
|---|---:|---|---:|---:|
| ≈ 100 mm | 35 | 99 / 100 / 101 | 0,47 | 0 |
| ≈ 200 mm | 10 | 212 / 214 / 216 | 1,18 | +14 |
| ≈ 270 mm | 26 | 281 / 301,5 / 320 | 16,86 | +31,5 |

L’opérateur a corrigé la position de la cible pendant l’essai à 20 cm. Le palier à 239 mm précède cette correction et ne sert pas au calcul à 200 mm. Vers 27 cm, deux groupes alternent autour de 284 et 318 mm. Aucune compensation systématique ne peut être justifiée par ces trois observations.

### Détection et fonctionnement simultané

En M092-D, 25 réponses montrent un appui et une distance valide, 267 un mouvement et une distance valide. Les 15 cycles complets du PIR incluent les mouvements de cible. Chaque passage n’a pas été chronométré indépendamment. Le PIR attend 60 s au démarrage puis un état stable pendant 30 ms.

Sur le banc complet M092-P, 394 des 549 réponses capteurs présentent les trois valeurs valides. La distance est valide dans 545 réponses, dont 103 avec mouvement et 28 avec appui. Quatre invalides de statut 7 sont masquées. Le PIR est indisponible sur 151 réponses pendant les deux démarrages. Aucune régression de séquence ni donnée périmée observée pendant les périodes accessibles. Lors de l’émission IR, les réponses encadrantes affichent 249 mm sur la même publication. L’instant précis d’une acquisition pendant la trame reste inconnu.

### IR et réception réelle

Trame NEC standard, adresse 04, commande 02, octets 04 FB 02 FD transmis bit faible en premier. Porteuse demandée de 38 kHz. La trame historique 20DF10EF correspond à la mise en marche ou à l’arrêt et a été écartée. La source produit les mêmes octets Volume + dans les deux profils portables. La raison de la différence de réception entre les deux essais reste inconnue.

| Montage | Observation | Portée du résultat |
|---|---|---|
| Ancien geste sur LG | Une fin locale sans réaction visible | FAIL sur cet essai |
| Nouveau profil, bouton seul | 5 gestes confirmés, 5 cycles et 5 fins locales | Entrée et commande locale |
| Nouveau profil, Grove et caméra | 5 cycles et 5 fins locales, un éclair par appui selon l’opérateur | Émission optique observée |
| Nouveau profil, LG | 12 appuis, 12 relâchements, 12 fins locales, volume de 0 à 12 | PASS fonctionnel sur la série |

Les compteurs sont séparés par démarrage. La réception repose sur l’observation de l’écran par l’opérateur. Aucune mesure de portée maximale, de fréquence réelle ou de compatibilité avec d’autres téléviseurs. Le champ received reste nul.

## 4. Wi-Fi, HTTP et stabilité

| Fenêtre | Réponses conformes / tentatives | Interprétation |
|---|---:|---|
| C, installation | 1 697 / 1 698 | Une expiration health. Neuf routes observées |
| D, simultané 240 s | 1 234 / 1 234 | Routes capteurs et actionneurs |
| D, interruption réseau | 340 / 357 | 16 expirations consécutives et une isolée. Retour sans redémarrage, compteur de reconnexion de 0 à 1 |
| O, LED corrigée | 1 668 / 1 668 | Neuf routes, 210,69 s sans IR |
| P, premier essai LG | 1 584 / 1 596 | Douze expirations |
| P, campagne complète | 2 531 / 3 030 | 83,53 % après mise en service. Continuité en échec |
| R, bouton seul | 771 / 771 | Aucun redémarrage détecté |
| R, caméra | 804 / 804 | Aucun redémarrage détecté |
| R, déplacement et TV | 526 / 633 | 107 expirations et deux changements de démarrage. 102 / 102 sur la fenêtre des gestes, incluse dans cette ligne |

Les campagnes ont des durées et des fréquences différentes. Les taux ne sont pas cumulés. Une réponse HTTP valide peut contenir un statut de mesure invalide correctement masqué. Les 34,898 s entre réponses lors du blocage Wi-Fi incluent la coupure. Le délai de reconnexion après rétablissement n’a pas été isolé.

| Latences sur réponses réussies (ms) | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|
| C, routes confondues | 81,57 | 381,23 | 566,98 | 929,83 |
| P, banc complet, sensors | 173,23 | 292,78 | 318,12 | 1 246,85 |
| P, banc complet, actuators | 43,55 | 63,50 | 75,64 | 503,44 |
| R, bouton seul, sensors | 163,47 | 281,47 | 298,87 | 369,44 |

**Stabilité sur 30 minutes — FAIL pour la continuité du banc.** Sur 1 823,447 s après le début de la première requête réussie, un redémarrage inattendu a été suivi d’une récupération après sept expirations. Après environ 14 minutes, la BreadVolt s’est éteinte par manque de batterie selon l’opérateur. Les 492 expirations finales restent au bilan. Avant cette perte durable, 2 531 requêtes conformes sur 2 538, soit 99,72 %. Mémoire libre observée de 207 096 à 213 020 octets sur deux démarrages. L’épuisement de la batterie explique la coupure finale. La cause du premier redémarrage reste ouverte.

## 5. Logiciel et installation

| Référence | Contrôles natifs sur PC | Collecteur synthétique |
|---|---|---|
| M091.3, rejeu de référence | 377 / 377 | 12 / 12 |
| M092 initial | 433 / 433 | 18 / 18 |
| M092-O | 474 / 474 par profil, deux profils | 19 / 19 |
| M092-Q | 481 / 481 par profil, série, double geste et appui simple | Pas de nouvelle campagne distincte revendiquée |

Les campagnes se recouvrent. Les doubles simulent les périphériques et ne comptent pas comme essais physiques. Les essais PC ont notamment exercé les temporisations, le maintien, les répétitions périodiques, les erreurs, les trames et la publication HTTP. Les incidents de compilation et le scénario initial de lecture périmée sont conservés dans les preuves.

[Sources du profil installé](https://github.com/IopjklAd/Milescorp/commit/c12343946317b065c42ccec8c408662878ed7911). Image privée de 1 091 824 octets. Vérification des sources, options, partitions, empreinte et identité de la carte. Quinze échecs de lots série ont nécessité des reprises. Les 89 blocs ont finalement été acceptés, puis la vérification indépendante de l’application entière et le redémarrage ont réussi. Aucun secret ni binaire privé dans cette publication.

## 6. Travaux restants

1. Contrôler hors tension la LED et ses contacts, puis vérifier son remplacement avec le bouton et l’indépendance vis-à-vis du PIR.
2. Capturer la cause du redémarrage sur liaison série fiable, contrôler l’alimentation sous charge et reprendre les 30 minutes sur le montage complet, sous alimentation continue.
3. Refaire les mesures de distance sur cible mate fixe à des distances contrôlées. Examiner les deux groupes de mesures vers 27 cm, les statuts invalides et la récupération après erreur I²C.
4. Pour M046.1, prévoir un profil distinct 1.1/dev.2, trois entrées dont motion_01, la fraîcheur, les valeurs nulles et la déduplication par démarrage. Séparer le diagnostic des sorties des mesures. L’API actuelle n’a pas été modifiée.

Le résultat acquis est le pilotage local du volume sur la LG testée. La qualification de stabilité, la métrologie et la fiabilité du montage restent ouvertes.
