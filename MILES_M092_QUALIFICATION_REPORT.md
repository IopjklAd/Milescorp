# M092 · Intégration du firmware ESP32 classique

**PARTIAL · 17 décembre 2026** · Branche `feature/miles-firmware-v0.1.0` · Candidat `0.1.0-dev.2`

[Preuves expurgées](MILES_M092_EVIDENCE.md) · [Brochage à confirmer](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) · [Contrat 1.1](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md) · [M091.3](MILES_M091_3_QUALIFICATION_REPORT.md)

## M092-R · 18 décembre 2026 · Volume + confirmé sur LG 49LF5400-ZB

[Compte rendu complet de la campagne M092](MILES_M092_COMPTE_RENDU.md)

**PASS pour la commande locale par appui sur le téléviseur testé. M092 reste PARTIAL.** L’opérateur confirme 12 appuis sur le bouton et une augmentation du volume de 0 à 12. Sur le même démarrage, le diagnostic a enregistré 12 appuis filtrés, 12 relâchements, 12 soumissions et 12 fins locales. Le dernier maintien n’a pas répété la commande. L’observation de l’écran complète les compteurs, sans accusé de réception électronique ni relevé vidéo individuel des 12 changements.

Le profil M092-Q installé et vérifié sur l’ESP32 classique utilise P26 pour le bouton, P4 pour le Grove 101020026 et une commande NEC Volume + par appui. Il fonctionne aussi sans Wi-Fi. Le test caméra a montré un éclair par appui selon l’opérateur. Les [preuves](MILES_M092_EVIDENCE.md) distinguent le bouton seul, l’essai optique et l’essai TV. Le premier essai LG de M092-P reste un échec documenté. La cause de la différence de résultat n’est pas établie.

Le résultat porte sur le banc mobile avec bouton et émetteur. Il reste à contrôler la LED verte, à diagnostiquer le redémarrage inattendu de M092-P et à reprendre les 30 minutes avec tous les périphériques sous alimentation continue. La fiabilité de la liaison de programmation USB reste à surveiller.

## M092-Q · 18 décembre 2026 · Une commande Volume + par appui

**PASS logiciel, matériel en attente.** Le [profil à appui simple](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md) envoie Volume + au passage à l’état appuyé après filtrage de 50 ms. Le relâchement permet une nouvelle commande. Aucun redémarrage nécessaire. Le mode fonctionne sans réseau et conserve le même code NEC candidat. Un appui maintenu au démarrage doit être relâché avant usage.

Les trois profils ont réussi chacun 481 vérifications sur PC. Application privée compilée et vérifiée hors ligne. Cette modification porte sur le déclenchement uniquement. La réception par le LG reste à démontrer. La LED signalée défectueuse est exclue de l’essai TV. Les réserves de stabilité restent ouvertes.

## M092-P · 18 décembre 2026 · Essai infrarouge sur LG

**PARTIAL pour M092. Stabilité et commande TV en échec.** Le 18 décembre, sur le banc complet alimenté par BreadVolt, le PIR et l’IR partagent le 3V3 de la BreadVolt avec une masse commune à l’ESP32. Le télémètre, le PIR et le bouton ont publié ensemble. Le geste P26 a déclenché une commande IR pendant les acquisitions et l’opérateur a vu un éclair à la caméra. Il signale que la LED verte ne fonctionne plus malgré la commande logique. Aucune panne de composant isolée.

**FAIL pour la continuité sur 30 minutes.** Surveillance de 1 823,447 secondes à partir du début de la première requête réussie. 2 531 réponses conformes sur 3 030 requêtes (83,53 %). Un redémarrage inattendu avec récupération, puis une perte de contact persistante après environ 14 minutes. L’opérateur a confirmé après la capture que la BreadVolt s’est éteinte faute de batterie. Cette coupure explique la perte finale de contact. La cause du redémarrage antérieur reste inconnue. Les 492 expirations finales restent au bilan du banc. La stabilité du firmware sur 30 minutes sous alimentation continue reste à qualifier. Les [preuves](MILES_M092_EVIDENCE.md) donnent les mesures par route et les tentatives hors campagne. Prochain diagnostic sur alimentation contrôlée avec journal série, contrôle de la LED hors tension et nouvelle campagne complète après investigation.

**Essai TV du 17 décembre.** Le bouton P26 a armé le gestionnaire. L’ESP32 a enregistré une seule soumission et une fin locale sans défaut. L’opérateur n’a observé aucune réaction de la TV. Aucun chiffre de volume disponible. Le résultat ne permet pas de localiser la panne entre la sortie P4, l’émetteur, la propagation et le décodage par la TV.

La construction de la trame correspond au code candidat documenté. Avant un nouvel essai TV, contrôler le signal du Grove sur le banc et, si possible, comparer la trame à celle de la télécommande d’origine avec un récepteur IR. Aucune modification du firmware sur cette base.

Le banc mobile avec bouton et IR a fourni 1 584 réponses conformes sur 1 596 en 423 s. Les 12 expirations figurent dans les [preuves](MILES_M092_EVIDENCE.md). Le 18 décembre, l’opérateur indique que le PIR utilise le 3V3 et le GND de la BreadVolt. Les résultats du banc complet ci-dessus sont distincts de cet essai. Les résultats M092-O et antérieurs restent limités à leurs montages.

## M092-O · 17 décembre 2026 · La LED ne réagit plus au mouvement

**PASS pour la modification demandée. M092 reste PARTIAL.** Le PIR continue de publier les mouvements. La LED verte indique les appuis, les émissions IR en cours et la perte de connexion Wi-Fi. Le firmware installé sur l’ESP32 classique conserve P26 pour le bouton et P25 pour XSHUT.

Avec mouvement et bouton relâché, les 224 contrôles comparables avant installation commandaient l’allumage. Après installation, les 250 contrôles comparables indiquent une LED éteinte. Les quatre appuis confirmés par l’opérateur correspondent à quatre cycles enregistrés et la LED a réagi. La capture de 210,69 secondes a donné 1 668 réponses HTTP conformes sur neuf routes.

Les deux profils ont réussi chacun 474 contrôles natifs. Le collecteur a passé ses 19 tests. Malgré des interruptions série, la vérification indépendante des 1 092 000 octets de l’application a réussi. Les [preuves](MILES_M092_EVIDENCE.md) détaillent le transfert et les latences. Les incidents précédents du bouton restent documentés.

L’essai sur le LG est prévu avec le bouton et l’émetteur seuls. La stabilité de 30 minutes avec tous les périphériques reste distincte. Aucune réception TV n’est déduite des essais sur PC.

## M092-N · Contrôle du bouton P26 les 16 et 17 décembre

**PARTIAL.** Le 17 décembre, bouton seul, les trois gestes confirmés ont produit six transitions et trois cycles complets. Le firmware a publié des appuis de 868, 899 et 1 071 ms. La LED externe était débranchée. Voir les [preuves détaillées](MILES_M092_EVIDENCE.md).

Le 16 décembre, la série en attente de confirmation en M092-M avait échoué malgré trois gestes. P26 a ensuite détecté un niveau bas avec une résistance puis un maintien au démarrage et le relâchement du bouton. Trois cycles supplémentaires ont été comptés correctement. Après un redémarrage bouton relâché, trois gestes ont produit quatre cycles. L’appui de contrôle suivant a été compté une seule fois.

La cause des échecs intermittents reste ouverte. Le 17 décembre, un intervalle de 514 ms entre lectures a été observé autour d’une requête HTTP lente. Les trois appuis ont été détectés malgré ce délai. Le programme et son filtre restent inchangés. La validation après remontage, la réception TV et la stabilité de 30 minutes avec tous les périphériques restent à vérifier.

## M092-M · Bouton P26 et LED puis bouton seul

**PARTIAL.** Les trois appuis confirmés sur le premier montage ont échoué. Aucune transition de P26 et aucune commande d’allumage sur 444 observations. L’opérateur n’a vu aucune réaction de la LED. La déconnexion du PIR n’a pas été confirmée séparément.

Sur le second montage annoncé avec le bouton seul, aucune transition n’est visible jusqu’à 67 918 lectures cumulées, sans confirmation des gestes sur cette seconde série. Le succès M092-I reste documenté. Les durées de fonctionnement sont compatibles avec un seul démarrage depuis M092-L. Ces résultats ne permettent pas d’attribuer le défaut à la LED, au PIR ou au firmware. [Preuves détaillées](MILES_M092_EVIDENCE.md).

Aucune modification de production. Réception IR et stabilité du montage complet toujours en attente.

## M092-L · Trois appuis sans télémètre

**FAIL pour le bouton avec PIR et LED, PARTIAL pour M092.** Les trois appuis confirmés n’ont produit aucune transition brute sur P26. Le temps maximal entre lectures du bouton est passé de 112 ms à 23 ms sur ce démarrage. Le télémètre était indisponible sur les 439 relevés. La présence du module et la production de distances ne sont donc pas nécessaires pour reproduire le défaut. Son gestionnaire reste actif en recherche du module absent.

Les 1 425 requêtes ont réussi. La commande LED suit les états stables du PIR, sans réaction visuelle rapportée pendant les appuis. La comparaison suivante doit conserver le bouton et la LED et retirer uniquement le PIR. Le test IR et la stabilité complète restent en attente. [Preuves détaillées](MILES_M092_EVIDENCE.md).

## M092-K · Appui confirmé avec les capteurs branchés

**FAIL pour l’appui sur le montage réassemblé, PARTIAL pour M092.** L’opérateur a confirmé un appui sur P26. Le compteur a avancé de 5 131 lectures entre les relevés sans enregistrer le moindre changement de niveau. Les trois cycles réussis bouton seul restent acquis. L’anti-rebond et la LED ne suffisent pas à expliquer le défaut.

Le test d’intégration simulait mal la sélection des entrées. Le banc corrigé contrôle désormais le mode et la broche. Un nouveau scénario combine des appuis avec le PIR, la mesure de distance puis une erreur I²C. Les deux profils réussissent chacun 473 contrôles sur PC, sans reproduction de l’échec physique. [Preuves et limites](MILES_M092_EVIDENCE.md).

Aucune modification de production. Une interaction logicielle propre à la carte reste possible, tout comme un changement du circuit électrique. Prochaine comparaison avec le seul télémètre retiré. La réception TV et la stabilité complète restent ouvertes.

## M092-J · Remontage du PIR, de la LED et du télémètre

**PARTIAL**. L’émetteur IR reste débranché. Après 21 délais dépassés avant le retour de COM6, les neuf routes ont répondu correctement sur 1 587 requêtes en 200 secondes. La commande LED suit les états stables du PIR. Le télémètre publie 113 mesures valides sur 121 publications distinctes, sans distance de référence.

Le compteur de P26 a atteint 12 592 lectures sans changement brut lors du contrôle complémentaire. Les trois appuis demandés sur le montage réassemblé restent à confirmer. Ce relevé seul ne démontre ni une nouvelle panne ni une interférence. Le succès obtenu bouton seul en M092-I reste acquis. La réception TV et la stabilité de 30 minutes avec IR restent à vérifier. [Preuves détaillées](MILES_M092_EVIDENCE.md).

## M092-I · Bouton seul sur P26

**PASS pour le bouton seul, PARTIAL pour M092.** Un appui confirmé sur le premier montage n’a produit aucun changement brut. Après retrait des autres périphériques signalé par l’opérateur, les trois appuis et les trois relâchements sont visibles à la fois sur l’entrée P26 et dans les publications HTTP. Six transitions, retour au repos, aucune soumission IR. Le firmware est resté identique.

L’entrée P26 et le traitement des appuis ont donc fonctionné ensemble. La cause de l’échec initial reste indéterminée. Le comportement de P5 reste à part. La commande de LED est mesurée par logiciel, sans confirmation optique sur ce montage. Même débranché selon l’opérateur, le PIR est publié à zéro avec un statut valide. Le télémètre est bien indisponible.

Il reste à refaire les gestes après remise en place des périphériques en conservant le bouton en place, puis à vérifier la réception TV et la stabilité complète. Les [preuves](MILES_M092_EVIDENCE.md) distinguent les mesures du bouton des délais dépassés pendant la remise en configuration.

## M092-H · Installation P26 et première capture

**PARTIAL**. Le profil de comparaison P26 avec XSHUT P25 est installé et vérifié intégralement. Malgré plusieurs interruptions série, la vérification finale couvre les 1 092 000 octets de l’application. Le démarrage, le Wi-Fi et les neuf routes ont été observés sur la carte.

Sur trois minutes, 1 380 requêtes ont réussi. L’entrée P26 est restée haute, sans front détecté. Les appuis demandés pendant cette fenêtre restent sans confirmation. Le relevé est compatible avec un bouton au repos. Il ne permet pas de trancher entre les chemins P5 et P26.

À poursuivre avec trois appuis courts et la lecture des compteurs avant tout test d’émission. Réception LG et stabilité du montage complet pendant 30 minutes non qualifiées. [Preuves détaillées](MILES_M092_EVIDENCE.md).

## M092-G · Comparaison du bouton sur GPIO26

**PARTIAL**. Le diagnostic P5 précédent a enregistré 10 664 lectures sans aucun changement de niveau malgré les appuis signalés. Le compteur de publication peut progresser même quand le contact reste ouvert. Rien ne démontre à ce stade une défaillance de la broche ou une erreur du filtre.

La variante de comparaison sélectionne GPIO26 à la compilation. GPIO5 reste le choix par défaut. Les deux profils réussissent chacun 466 contrôles natifs. Les 19 tests du collecteur passent et le binaire privé P26 est vérifié. Voir les [preuves](MILES_M092_EVIDENCE.md) et le [brochage](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md).

Le téléversement est autorisé mais reste en attente de confirmation du déplacement du fil et du mode BOOT. Le dernier diagnostic installé reste celui sur P5. Aucun résultat matériel P26, aucune réception TV et aucune stabilité de 30 minutes du montage complet ne sont revendiqués.

## M092-F · Diagnostic matériel du 15 décembre 2026

**PARTIAL**. La LED verte était raccordée à P15. Le retour sur P13 a rétabli la réaction au mouvement, confirmée par l’opérateur. Le remplacement des câbles du bouton n’a pas rétabli sa lecture.

Le diagnostic P25 a été téléversé après autorisation. La comparaison intégrale des 1 092 000 octets a réussi malgré plusieurs interruptions série. Le firmware a redémarré et les neuf routes ont répondu.

**Échec de la qualification du bouton.** Sur 10 664 échantillons depuis le démarrage, aucun front brut sur GPIO5, y compris pendant les appuis confirmés. Intervalle maximal entre lectures de 112 ms. Le niveau d’entrée reste haut avant filtrage. Ce constat est indépendant des mouvements du PIR et de la cadence des requêtes HTTP. Le composant ou le raccordement précis en cause reste à isoler.

Les [preuves](MILES_M092_EVIDENCE.md) conservent les essais avant et après correction du témoin, les reprises série et les compteurs. Aucun envoi IR pendant ces essais. Réception LG et stabilité du montage complet pendant 30 minutes restent à qualifier. Les mentions d’attente d’autorisation dans les sections précédentes décrivent la situation avant M092-F.

## M092-E · P25 et diagnostic du bouton · 15 décembre 2026

**PARTIAL**. La variante portable a été installée et contrôlée le 14 décembre après le déplacement de XSHUT de GPIO16 à P25. Les neuf routes ont répondu, avec une expiration sur 288 requêtes. Le 15 décembre, avant instrumentation, les sources et l’image locale concordaient avec le dossier du téléversement. Le profil actif attend un geste local en deux temps pour tenter un unique Volume + par démarrage.

**Cause de la lecture à zéro non établie sur la carte.** L’opérateur rapporte que le bouton actionne une LED sur banc indépendant et que le Grove émet un signal visible à la caméra. Leurs essais indépendants ne vérifient ni le contact vers GPIO5 dans le montage complet ni la réception par la télévision. Les séquences 52 à 65 à zéro se reproduisent sur double par simple publication périodique. Une consultation trop espacée peut aussi manquer un appui. Les trois appuis de M092-D restent des observations sur le précédent montage.

- GPIO5 est actif bas, avec rappel interne et filtre de 50 ms. Aucun conflit de broche démontré. Ni le PIR ni la distance ne conditionnent directement l’armement.
- Ajout des niveaux, fronts, compteurs et intervalles dans [la télémétrie](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md). La logique du bouton et du geste IR est conservée.
- 466/466 tests natifs sur chacun des deux profils, 19/19 tests synthétiques et deux rejeux réussis. Image privée de diagnostic P25 compilée et vérifiée.
- À cette étape, le diagnostic n’a pas été téléversé. Il reste à comparer les niveaux physiques aux compteurs, à observer Volume + sur le LG et à effectuer 30 minutes avec les cinq périphériques. Les résultats matériels antérieurs ne sont pas transférés au nouveau binaire.

Les [preuves](MILES_M092_EVIDENCE.md) distinguent l’installation du 14 décembre, les observations de l’opérateur et les tests logiciels du 15 décembre. Le [brochage](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) précise les deux profils.

## M092-D · 14 décembre 2026 · Résultats sur cible et après coupure

**PARTIAL**. Les trois entrées réagissent sur le montage à quatre périphériques. La LED verte a été vue allumée puis éteinte lors des essais du bouton et du PIR. Aucun changement de programme, de branchement ni d’étalonnage réalisé par cette étape. Les [preuves M092-D](MILES_M092_EVIDENCE.md) complètent les observations de démarrage M092-C.

| Essai | Résultat et réserve |
|---|---|
| Relevé simultané de 240 s | 1 234/1 234 requêtes réussies sur les routes capteurs et actionneurs. Trois entrées par réponse capteurs. Aucune valeur périmée ni redémarrage détecté |
| Bouton | Trois appuis et trois relâchements, sans transition supplémentaire publiée. 25 réponses avec appui et distance valide |
| PIR | 15 cycles complets observés pendant l’ensemble des gestes, dont les déplacements de cible. 267 réponses avec mouvement et distance valide. Impossible d’attribuer chaque cycle à un geste particulier |
| LED | Confirmation visuelle par l’opérateur et concordance logique sur les 578 diagnostics comparables. Pas de mesure du délai optique |
| VL53L3CX | Retour de valeurs valides face à la cible. 612 réponses valides sur 617 pendant la première capture. Cinq lectures invalides correctement masquées. La dispersion et une alternance entre publications demandent investigation |
| Interruption Wi-Fi individuelle | Reprise sans redémarrage, compteur de reconnexions passé de 0 à 1. Écart de 34,898 s entre deux réponses capteurs. 16 expirations consécutives et une expiration isolée sur la fenêtre dédiée, 340 succès sur 357 essais |

**Mesures à la règle** — les repères sont approximatifs. Médiane de 100 mm vers 10 cm (35 publications) et de 214 mm vers 20 cm (10 publications après repositionnement). Le premier palier intermédiaire à 239 mm est conservé dans la chronologie et exclu de la comparaison à 20 cm, l’opérateur ayant corrigé la position. Vers 27 cm, deux groupes alternent avec des médianes de 284 et 318 mm. La répétabilité varie avec la scène. L’exactitude reste à qualifier. Les 368 interrogations de cette série ont réussi, y compris deux réponses avec distance invalide masquée.

**Reste à faire** — confirmer la disponibilité de GPIO16 et la capacité du rail 3,3 V avant d’ajouter l’émetteur hors tension. Réception sur le LG, coexistence pendant l’émission IR et stabilité de 30 minutes à cinq périphériques restent ouvertes. Aucun essai IR effectué. Les relevés précédents sont conservés ci-dessous avec leurs conditions initiales.

## Décision M092-C · 14 décembre 2026

**Installation vérifiée, qualification physique partielle.** L’opérateur a confirmé le montage à quatre périphériques et autorisé le téléversement sans émission IR. Le contrôle intégral de l’application a réussi. Le firmware a redémarré et exposé les trois entrées du schéma 1.1 en Wi-Fi. Le nouveau profil reste un candidat de développement.

Sur trois fenêtres, **1 697 requêtes conformes sur 1 698** (99,94 %). Les neuf routes ont répondu. Une expiration sur `/api/health` à 2 s reste inexpliquée. Sur les succès, toutes routes et fenêtres confondues, P50 de 81,57 ms, P95 de 381,23 ms, P99 de 566,98 ms et maximum de 929,83 ms. Les requêtes capteurs et actionneurs dominent ce total. Voir les [preuves par fenêtre et par route](MILES_M092_EVIDENCE.md).

| Fonction | Observation réelle | Réserve |
|---|---|---|
| SEN0378 | 709 lectures invalides sur 709, dont 363 statuts 4 et 346 statuts 7. Valeurs masquées et séquences en progression | Anomalie à reproduire avec cible confirmée. Impossible de conclure sur la cause, l’exactitude ou la répétabilité |
| Bouton | Repos à zéro et publications périodiques | Appuis, relâchements et anti-rebond physiques à vérifier. Le repos ne prouve pas la continuité du contact |
| PIR | Stabilisation puis premier état à zéro à 60 198 ms. Publications périodiques | Détection, maintien et retour au repos à vérifier |
| LED | Commande éteinte sur les 709 lectures de diagnostic | Pas de confirmation visuelle |
| Émetteur | Débranché, aucune commande | Réception LG, émission et coexistence optique non testées |

Aucun geste confirmé pendant la capture. Les tests de stimulation restent ouverts. La simultanéité observée couvre la publication des trois entrées et le service des diagnostics. Aucun redémarrage détecté dans les fenêtres. La reprise après le reset de fin de transfert est observée. La coupure Wi-Fi individuelle et la stabilité de 30 minutes à cinq périphériques restent à réaliser.

**Prochaine étape** — synchroniser une nouvelle capture avec la mise en place d’une cible mate, les appuis et les passages devant le PIR. Conserver l’IR débranché. Avant toute extension, confirmer le modèle du module, la disponibilité de GPIO16 et la marge du régulateur 3,3 V. Tout changement de raccordement se fait hors tension. Les sections antérieures ci-dessous décrivent les étapes logicielles et leur protocole.

## Décision initiale · 13 décembre 2026

Le profil complet est compilé avec la configuration d’exemple. Les essais logiciels passent. L’installation M092, les essais individuels physiques, les mesures Wi-Fi et les 30 minutes réelles restent en attente. Aucun téléversement, aucun accès série, aucune émission physique et aucune modification du câblage pendant cette étape. Les autorisations M091 ne sont pas reprises pour M092. Les mesures antérieures de M091.3 ne sont pas attribuées au nouveau firmware.

## Audit et intégration

Au départ les branches locales et distantes du firmware et de l’API concordaient avec les références de mission. Worktree firmware propre avant inscription de TASK-M092. Les modifications préexistantes du worktree API sont hors périmètre. Aucun changement de M046, du S3, de l’ISO, des travaux de Stan ou du pilote de distance. Le capteur sonore est exclu.

L’opérateur confirme l’ESP32-D0WD-V3 révision 3.1 avec flash 4 Mo, le bouton R1381B, le PIR Grove 101020793, la LED verte avec résistance de 220 Ω et le Grove IR 101020026. La cible est un téléviseur LG 49LF5400-ZB. Le 14 décembre 2026, l’opérateur a confirmé le DFRobot SEN0378. Seuls la disponibilité de GPIO16 sur la carte porteuse et le budget du régulateur restent à établir avant la mise sous tension du banc complet. Le [tableau fil à fil](hardware/packages/esp32-classic/hardware_qualification/M092_PINOUT.md) précise les vérifications préalables, notamment le tirage de SIG du PIR vers VCC_IN, le rail 3,3 V et la disponibilité de GPIO16.

| Périphérique | Résultat logiciel | Réserve physique |
|---|---|---|
| Distance GPIO22 SDA, 21 SCL, 16 XSHUT | Corrections de tampon et statuts M091.3 conservés. Indisponibilité I²C et reprise rejouées | Exactitude, répétabilité sur ce build et interférences optiques à mesurer |
| Bouton GPIO5 | Gestionnaire inchangé, anti-rebond 50 ms, événement et période de 2 s vérifiés | Débranché et relâché peuvent produire la même valeur |
| PIR GPIO27 | Garde de 60 s, filtre de 30 ms, état initial sans fausse transition, échantillonnage et horodatage distincts | Délai de maintien et sensibilité dépendants de la variante. Une entrée flottante peut produire des niveaux trompeurs |
| IR GPIO4 | L’ancienne fonction retournait toujours faux. Envoi NEC standard par RMT asynchrone, verrou local, expiration, aucune commande réseau | Porteuse, polarité en sortie, portée et réception par appareil non vérifiées |
| LED GPIO13 | Remplacement du délai absolu fragile au débordement par un clignotement non bloquant. Priorité aux événements locaux | Polarité, résistance et visibilité à confirmer |

L’ancienne gestion LEDC mélangeait canal et broche. Une seule ressource RMT assure désormais la modulation. IRremote 4.4.1 a été vérifiée séparément à la compilation pour l’envoi NEC. Les attentes actives du chemin d’envoi logiciel motivent l’utilisation de RMT. Le témoin et le diagnostic IR rapportent l’état logique. Ils n’établissent aucune réception ou émission optique.

## Résultats logiciels · avant installation

- Référence M091.3 inchangée, 377/377 contrôles natifs et 12/12 tests synthétiques du collecteur.
- Candidat M092, 433/433 contrôles natifs et 18/18 tests synthétiques du collecteur. Le total inclut les régressions adaptées au nouveau contrat.
- Sur doubles, les trois entrées sont servies pendant un envoi RMT simulé. Le bouton change, le PIR reste détecté et la distance reste valide. La fin locale et le retour au repos sont observés. Relecture sans socket des neuf routes et de 19 instantanés du sketch.
- Compilation propre réussie. Flash utilisée 1 091 260 / 1 310 720 octets (83 %). Variables globales 61 868 / 327 680 octets (18 %). Le tas libre sous charge reste à mesurer.
- Aucun résultat physique M092. Taux HTTP, P50, P95, P99, maximum, fréquence effective, mémoire libre, durée de reprise Wi-Fi, redémarrages et stabilité de 30 minutes sont **non mesurés**.

## Complément M092-A · Audit électrique et logiciel

Les schémas sont compatibles avec les affectations retenues sous les conditions du plan. Aucune modification fonctionnelle. Les cinq nouvelles assertions sur le double RMT passent dans le banc de périphériques (25/25, dont 20 déjà comptées dans la campagne initiale). Le calcul d’IRremote 4.4.1 a été vérifié séparément sur trois vecteurs. Volume + correspond au candidat 0x20DF40BF dans la convention historique. La trame 0x20DF10EF correspond à Marche/Arrêt. La [table de conversion](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md) distingue les formats. Compatibilité de la cible réelle encore ouverte. Aucune commande envoyée.

## Protocole de qualification · progression indiquée en tête

1. Suivre l’ordre du plan M092-B depuis une carte hors tension et sans périphérique, puis contrôler le câblage et l’alimentation. Retenir Volume + sur le LG uniquement après vérification des conditions d’essai, sans utiliser la trame historique de Marche/Arrêt. Recueillir l’autorisation M092. Vérifier de nouveau la puce et l’image privée avant écriture, puis comparer toute l’application écrite. Vérifier le démarrage sans commande IR.
2. Sur le montage validé, isoler les stimuli. Pour le bouton, faire trois cycles d’appui et de relâchement, comparer les transitions et la publication périodique. Pour le PIR, attendre au moins 60 s, provoquer trois cycles espacés par un retour au repos réel. Consigner le délai observé, les changements et la fraîcheur. Pour chaque changement électrique nécessaire, débrancher toute alimentation. Désactiver le profil PIR pour une campagne où il est absent.
3. Pour la distance, utiliser une surface mate et au moins trois positions mesurées depuis la face optique. Relever les séquences distinctes, les statuts, le taux valide, le biais et la dispersion par position. Sans référence mesurée, limiter la conclusion à la répétabilité. Comparer à scène fixe les acquisitions pendant et hors émission IR.
4. Observer la LED au repos, en mouvement, pendant un appui et hors Wi-Fi. Une commande IR unique exige armement local et code confirmé. Vérifier séparément soumission, fin locale et réaction de la cible. Refaire une série de manipulations combinées, contrôler la progression des trois séquences et rechercher les interruptions.
5. Avec le [collecteur indépendant](hardware/packages/esp32-classic/hardware_qualification/check_http.py), vérifier les neuf routes, les identités de démarrage et le retour après redémarrage. Isoler dans une campagne dédiée la coupure individuelle autorisée du Wi-Fi de la carte. Garder les erreurs et les délais dépassés. Enfin lancer une campagne d’au moins 1 800 s avec tout le montage, sans coupure planifiée. Conserver les quantiles, les échecs, les niveaux de mémoire, les états invalides, les répétitions et les redémarrages. Une réponse HTTP conforme peut contenir une mesure indisponible.

## Impact sur M046.1

Le décodeur M046 est verrouillé sur dev.1, schéma 1.0 et deux entrées. Il rejettera le profil M092. Ajouter un profil strict dev.2/1.1 avec `motion_01`, `changed_at_ms`, persistance des transitions et statistiques binaires séparées. Conserver le profil précédent, la déduplication et la distinction entre capteurs et sorties. Le [contrat](hardware/packages/esp32-classic/hardware_qualification/M092_HTTP.md) détaille les adaptations.
