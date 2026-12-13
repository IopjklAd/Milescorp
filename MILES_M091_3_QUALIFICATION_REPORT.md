# MILES — Qualification M091.3

13 décembre 2026 · ESP32 classique · `feature/miles-firmware-v0.1.0` · base `b7d06fbf4a2d40f928ee3d40841c0bb2c5465f4a`

**PARTIAL.** Le défaut de tampon I²C est reproduit et corrigé sur les doubles. Les mesures de proximité sont répétables dans une fenêtre fixe. Aucune distance mesurée indépendamment ne permet de valider l’exactitude. [Protocoles et preuves](MILES_M091_3_EVIDENCE.md) · [Historique M091.2](MILES_M091_2_QUALIFICATION_REPORT.md)

## Résultats et périmètre

Les 377 contrôles natifs et les 12 tests synthétiques du collecteur passent. La compilation propre réussit. Application M091.3 téléversée et vérifiée intégralement. Trois redémarrages contrôlés avec retour des mesures, dont une indisponibilité transitoire. La campagne de 30 minutes inclut la coupure MAC et 31 expirations sur 1 424 requêtes. Après reprise, 1 456/1 456 réponses conformes sur plus de 30 minutes, prolongation comprise. La métrologie exige une référence mesurée.

Sur la carte avant correction, 35 publications valides sur 35 pour un objet blanc placé à environ 4 cm (moyenne 45 mm, écart type 0,535 mm). L’absence de règle interdit de calculer le biais et la RMSE. Après trois resets, première réponse valide à 4,745 s, 11,061 s et 4,627 s de fonctionnement. Un épisode transitoire de capteur absent. Sur 120 s et huit routes, 952 succès sur 952. La surveillance séparée a enregistré deux délais capteurs au seuil de 800 ms et un délai de statut à 2 s, sans reconnexion observée.

Le banc de régression a échoué huit fois avant correction puis réussi 74/74 sur le transport étendu. Flash 1 084 591 octets, RAM statique 61 684. Les résultats matériels antérieurs ne qualifient pas le correctif.

## Qualification matérielle du correctif M091.3

Après autorisation explicite, l’application de 1 084 752 octets a été écrite sur COM6 puis vérifiée intégralement. Le transfert s’est terminé sans échec de bloc. L’usage normal du transport et la récupération ont été exercés sur matériel. L’échec de mise en tampon a été injecté uniquement sur doubles.

- **Démarrage.** Retour de mesures valides sur trois redémarrages commandés, aux temps de fonctionnement 4,650 s, 4,581 s et 10,853 s. Un état transitoire `sensor_absent` au troisième essai, comme sur un des trois essais précédents. Une lecture HTTP préalable au troisième reset a dépassé le délai de 2 s. Cause non isolée.
- **Proximité.** 175 réponses strictes en 70 s, 35 publications distinctes, toutes valides. Moyenne 68,857 mm, médiane 69 mm, écart type 0,350 mm. La référence réelle n’est pas connue. Aucune conclusion sur l’exactitude ni sur un changement de calibration.
- **Réseau.** La fenêtre dédiée de 300 s a précédé le blocage. Celui-ci est intervenu pendant la campagne finale. Après les 56 s de blocage MAC signalées, la première réponse HTTP conforme a été observée environ 12,3 s après déblocage. Sept tentatives et une reconnexion sans changement de démarrage. L’heure de réassociation radio reste inconnue.
- **Stabilité.** Les 30 premières minutes, coupure comprise, donnent 1 393/1 424, code 1. Les 31 expirations consécutives se concentrent sur la coupure et la reprise. La prolongation de 190 s donne 152/152. Sur l’ensemble des deux exécutions, 1 545/1 576. Aucun redémarrage inattendu détecté.
- **Après reprise.** Sur environ 30 min 21 s depuis le premier cycle intégralement réussi, 1 456/1 456 réponses conformes. Les 182 observations simultanées sont valides. Latence de `/api/sensors` en ms, P50 48,50, P95 99,82, P99 349,04 et maximum 1 253,04. Cette fenêtre recouvre une partie de la campagne initiale. Les [preuves](MILES_M091_3_EVIDENCE.md) donnent les huit routes et les limites de l’horodatage.

## Diagnostic et essais discriminants

Les priorités ci-dessous sont des hypothèses qualitatives. Elles reflètent les observations du banc et ne constituent pas des probabilités mesurées.

| Anomalie | Hypothèses classées | Test et conclusion |
| --- | --- | --- |
| 45 à 131 mm pour une scène estimée à 1 m | En premier, objet proche, champ incomplet, réflexion parasite ou retour multiple. Ensuite faible signal, géométrie ou éclairage. Offset seul moins convaincant face à une telle variation. | En M091.2, 96/100 réponses invalides. Le statut 0 des quatre autres indique une cible acceptée par le pilote, sans prouver son identité. Un objet proche reproduit 45 mm. Aucun lien causal établi avec l’ancienne scène. Comparer un champ dégagé puis un obstacle latéral à distance fixe et enregistrer tous les retours ST. |
| Capteur absent au démarrage | Échec de sonde au démarrage ou lors du contrôle de disponibilité, puis temporisation de reprise. Cause électrique ou séquencement XSHUT possibles. | Trois resets par version. Indisponibilité reproduite une fois par version. Horodater à l’avenir la sonde, la phase du pilote et le code brut pour différencier ces chemins. |
| Délais HTTP | Variabilité de la liaison ou du client et attente du serveur synchrone plausibles. Blocage I²C intermittent possible. Un reset complet est moins compatible avec les identifiants observés. | Mesures par route et suivi du démarrage. Aucun diagnostic serveur synchronisé avec les expirations. Pour isoler la cause, mesurer simultanément connexion TCP, premier octet, durée de boucle et appels I²C. |
| Préfixe transmis | Chemin logiciel démontré en injection. Déclenchement spontané peu probable avec tampon correctement dimensionné. | Faire échouer chaque partie du registre et de la charge, contrôler les octets libérés et la transaction suivante. |

## Optique et acquisition

Le pilote copie `numObjs` et seulement `rangeData[0]`. Le gestionnaire utilise cette première entrée en mode moyen avec budget de 50 000 µs. Aucune liste multicible ne remonte à HTTP. Le mode, la sélection et la calibration restent inchangés. Changer arbitrairement de cible ou ajuster l’offset sur une estimation fausserait l’essai.

Sans objet retourné, aucune distance ne doit être publiée. Le statut 0 est nécessaire avec une plage de 1 à 4 000 mm. Les codes du pilote incluent 1 (dispersion), 7 (ambiguïté de portée), 12 (signal insuffisant avec cible) et 14 (distance invalide). L’absence de statut par cible est exposée par une valeur nulle. Aucune mesure de réflectance ni correction d’offset de banc n’a été effectuée. L’exactitude, les cibles multiples et le champ réellement vide restent ouverts.

## Correction I²C et portée

Dans le core installé Arduino-ESP32 4.0.0, `Wire.cpp` remet la longueur TX à zéro au début, refuse les octets au-delà de la capacité et renvoie le nombre accepté. La limite MILES de 254 octets plus deux octets d’index tient dans les 256 octets contrôlés par le gestionnaire. Avant correction, même une écriture courte finissait par `endTransmission(true)` avec les octets déjà en mémoire.

Dans [PWFusion_VL53L3C.cpp](hardware/packages/esp32-classic/MILES_FIRMWARE/src/miles_vl53/PWFusion_VL53L3C.cpp), les deux chemins incomplets appellent désormais `flush()` avant de terminer avec STOP. Sur ce core, cela efface les longueurs TX/RX. La HAL transforme la longueur zéro en sonde d’adresse et le chemin normal de fin libère le verrou. L’adresse peut donc être sondée, sans octet de registre ou de charge. Le code conserve le signal d’erreur. Le succès normal et le redémarrage répété de lecture sont inchangés.

Cette protection concerne le tampon avant émission. Elle ne répare pas une coupure pendant une trame déjà sur le bus, un tampon non alloué ou un bus physiquement bloqué. Revalider la sémantique de `flush` lors de tout changement de core. Aucune injection électrique ni manipulation de fils sous tension.

Le transport ST traduit un échec en `VL53LX_ERROR_CONTROL_INTERFACE`. Le pilote le classe en erreur I²C. Le gestionnaire invalide la donnée, expose l’indisponibilité sans distance et relance XSHUT après 5 s d’erreur ou 10 s d’absence. XSHUT est maintenu bas puis haut au moins 100 ms par état avant initialisation. Si le bus est déjà marqué prêt, sa configuration n’est pas systématiquement recréée. Une ligne bloquée durablement reste un risque.

## HTTP et réseau

Le traitement Wi-Fi puis capteurs précède `handleClient()` dans la même boucle avec un délai de 10 ms. Initialisation ST et accès Wire peuvent occuper cette boucle. Les mesures client ouvrent une connexion par requête et incluent réception et validation. Le délai socket ne borne pas nécessairement toute la durée de bout en bout. La reconnexion est demandée périodiquement et le compteur de succès exclut la connexion initiale.

## Décision pour M046

Préparer les contrats et les essais hors ligne. Différer l’intégration active reposant sur les distances jusqu’à une référence mesurée, un contrôle de champ vide et une explication des retours courts à longue distance. Conserver la distinction entre indisponible, invalide, périmé et valide. Prévoir une politique de reprise et de mise en défaut côté consommateur. Les délais hors coupure restent à expliquer. Aucune modification de l’API PC, de l’ISO ou du chantier ESP32-S3.
