# MILES — Preuves expurgées M091.3

13 décembre 2026 · [Rapport](MILES_M091_3_QUALIFICATION_REPORT.md)

### Critères fixés avant capture

Cible blanche mate fixe, perpendiculaire, couvrant le champ, intérieur hors soleil, référence mesurée depuis la face optique. Dégager les bords, le support, les doigts et les surfaces réfléchissantes. Prévoir 50, 100, 200, 300, 500, 750, 1 000, 1 500 et 2 000 mm selon les possibilités. Pour le mètre, répéter sur grande cible puis avec un obstacle proche décalé si le banc le permet. Sans cible, exiger un champ libre vérifié au-delà de la portée, sans réflecteur proche.

Par position, 70 s à 0,4 s nominal, au moins 30 publications distinctes observées (environ 34 publications périodiques attendues). Le seuil est descriptif, sans garantie statistique. Exiger au moins 94 % de publications valides et au moins 94 % des valides dans la tolérance. Pour une cible blanche, ±10 mm de 25 à moins de 90 mm, ±5 % de 90 à 110 mm inclus, ±2,5 % au-delà. Signaler chaque valeur hors tolérance sans l’écarter. Âge inférieur à 5 s pour toute donnée valide et horodatages croissants entre publications. Aucun PASS métrologique sans référence mesurée. Les erreurs HTTP sont comptées séparément.

Repères internes inspirés des tableaux 15 et 16 de [ST DS13204 rév. 9](https://www.st.com/resource/en/datasheet/vl53l3cx.pdf). ST caractérise notamment à 30 ms, sur champ rempli, à température nominale avec correction d’offset. Le montage MILES en mode moyen à 50 ms, sans réflectance, température, éclairement infrarouge ni étalonnage certifiés, ne reproduit pas ces conditions. Le taux de détection constructeur porte sur les acquisitions. Le taux sur publications observées est un indicateur différent, sensible aux changements de statut.

## Banc physique avant correction · application M091.2

Le collecteur réutilise [les contrôles stricts](hardware/packages/esp32-classic/hardware_qualification/check_http.py), y compris le média unique, le schéma, l’âge et l’identité comparée localement. Les traces restent locales. Les références physiques et les numéros de séquence ne sont pas déduits de la cadence des requêtes.

### Objet blanc proche

L’opérateur a indiqué environ 4 cm sans règle. Distance de référence inconnue. La cible mate, le champ rempli et l’alignement ne sont pas certifiés. Une capture de 70 s a donné 175 réponses conformes, zéro erreur, 35 publications distinctes valides sur 35, statut 0 pour les 35. Les 140 autres réponses répètent une publication. Séquences 83 904 à 85 297, soit 1 393 incréments d’acquisition entre extrémités. Les valeurs internes non publiées restent inconnues. Le compteur avance sur acquisition et seules les transitions d’état ou l’échéance périodique déclenchent une publication.

| Donnée | Résultat |
| --- | --- |
| Distribution | 44 mm × 5, 45 mm × 25, 46 mm × 5 |
| Min · moyenne · médiane · max | 44 · 45 · 45 · 46 mm |
| Écart type population | 0,535 mm |
| Intervalles min · médiane · max | 2 004 · 2 043 · 2 052 ms |
| Âge maximal observé | 2 020 ms |
| Latence P50 · P95 · P99 · max | 180,99 · 293,05 · 320,61 · 371,85 ms |
| Erreur absolue moyenne, biais, RMSE et hors tolérance | Non calculables sans référence |

Avec une référence r, retenir les erreurs x − r des publications valides distinctes, leur moyenne signée, la moyenne de leurs valeurs absolues et la racine de la moyenne de leurs carrés. Aucune exclusion des valeurs extrêmes. Aucune des neuf références mesurées n’était disponible. Les 44 à 46 mm recouvrent le bas de l’anomalie historique avec un objet réellement proche. La scène à 1 m et l’absence de cible n’ont pas été reproduites. La variation de 45 à 188 mm observée pendant la campagne HTTP séparée ne constitue pas un étalon.

### Redémarrage

Trois impulsions de reset série sur la carte identifiée, sans coupure d’alimentation ni écriture. Nouvelle identité de démarrage vérifiée. Interrogation à 250 ms après réponse, délai socket de 650 ms. Temps en ms de fonctionnement ESP32, sauf colonne client (origine au retour de la commande de reset). Les pertes avant disponibilité sont comptées séparément des campagnes en régime établi.

| Essai | Première réponse | Première réponse valide | Horodatage de la publication · séquence | Mesure | Temps client (s) | Sondes sans réponse avant valeur valide |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| 1 | valide | 4 745 | 4 674 · 84 | 35 mm | 5,027 | 5 |
| 2 | sensor_absent à 5 638 | 11 061 | 10 902 · 3 | 32 mm | 11,351 | 7 |
| 3 | valide | 4 627 | 2 621 · 43 | 37 mm | 4,912 | 5 |

Reprise sur 3/3. Les premières publications visibles sont déjà au-delà de la séquence 1. La première acquisition valide interne n’est donc pas datée. Les lectures de 32 à 37 mm après reset diffèrent de la fenêtre proche. La position et l’orientation n’ont pas été contrôlées indépendamment. Impossible d’attribuer cet écart à la calibration ou au reset seul.

### HTTP en régime établi

120 s, cycles séquentiels espacés d’au moins une seconde, délai socket 2 s, 119 cycles, 952 succès, aucune erreur. Temps en ms, rang supérieur sur les durées triées des succès. Les huit routes utilisent les méthodes et validations du collecteur M091.2. Aucun changement de démarrage observé.

| Route | N | Échecs | P50 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/` | 119 | 0 | 158.42 | 339.91 | 919.12 | 949.03 |
| `/api/health` | 119 | 0 | 45.54 | 76.97 | 83.83 | 238.21 |
| `/api/status` | 119 | 0 | 46.98 | 79.92 | 388.51 | 418.12 |
| `/api/ping` | 119 | 0 | 47.63 | 66.81 | 114.87 | 274.04 |
| `/api/echo` | 119 | 0 | 45.73 | 76.56 | 286.88 | 538.33 |
| `/api/telemetry` | 119 | 0 | 45.97 | 72.75 | 86.27 | 516.89 |
| `/api/capabilities` | 119 | 0 | 48.18 | 69.11 | 109.77 | 209.17 |
| `/api/sensors` | 119 | 0 | 48.40 | 83.11 | 126.19 | 412.38 |

### Surveillance Wi-Fi séparée

Sur 210 s environ, 587/589 sondes capteurs conformes, deux expirations (seuil 800 ms) à +30,339 et +40,265 s de début de requête. Premières réponses suivantes achevées à +31,373 et +41,348 s. Sur 100 lectures de compteurs consignées, 99 succès et une expiration (seuil 2 s). Les sondes réussies confirment la continuité du démarrage et du temps de fonctionnement. Compteurs de reconnexion et de tentative inchangés durant cette fenêtre. Ces événements ne démontrent pas une perte du lien Wi-Fi. Le test M091.2 a établi une reprise après déblocage, sans horodatage de l’action. Aucun délai précis de reconnexion ne peut être extrapolé.

## Banc logiciel du correctif

| Étape | Réussites | Échecs |
| --- | ---: | ---: |
| Transport étendu historique, préfixes attendus | 63 | 0 |
| Nouvelles attentes sur production initiale | 65 | 8 |
| Transport étendu après correction | 74 | 0 |
| Toutes campagnes natives après correction, transport inclus | 377 | 0 |
| Collecteur synthétique indépendant | 12 | 0 |

Les huit échecs avant correction couvrent deux positions de registre en lecture et six positions en écriture (0, 1, 2, 3, 5, 255). Le test final des gardes de temporisateur est conditionné à zéro échec, d’où 73 assertions exécutées lors du passage en échec. La suite finale conserve les 366 contrôles de référence, dont trois attentes renforcées sur les préfixes, et en ajoute onze. Les doubles observent les octets et la transaction suivante, sans modéliser le verrou matériel.

Détail natif par banc de `run_qualification.ps1 -NativeOnly` · JSON 16, spécifications 17, bouton 10, gestionnaire 42, pilote 42, transport 34, étendu 74, HTTP 130, intégration 12. Collecteur par `python -B -m unittest -v`. Compilation privée propre via `build_private.ps1`, ESP32 classique, core 4.0.0, configuration locale comparée à M091.2. Flash 1 084 591 / 1 310 720 octets (+72), RAM 61 684 / 327 680 (+0), image 1 084 752 octets. SHA-256 local identique dans les deux copies et le manifeste. Aucun binaire, identifiant matériel ou secret dans les preuves.


**PARTIAL.** Le défaut de tampon I²C a été reproduit puis corrigé sur les doubles. Les 377 contrôles natifs et les 12 tests synthétiques du collecteur passent. La compilation propre réussit. Application M091.3 téléversée et vérifiée intégralement. Trois redémarrages contrôlés avec retour des mesures, dont une indisponibilité transitoire. La campagne de 30 minutes inclut la coupure MAC et 31 expirations sur 1 424 requêtes. Après reprise, 1 456/1 456 réponses conformes sur plus de 30 minutes, prolongation comprise. La métrologie exige une référence mesurée.

## Essais physiques après téléversement · M091.3

### Transfert autorisé et démarrage

Le code compilé correspond au [commit de correction](https://github.com/IopjklAd/Milescorp/commit/93e14de5cd52a0a98457a12b4509f8f9868defc8). Contrôle préalable du SHA-256 de deux copies de l’image, puis identification du même ESP32-D0WD-V3 révision 3.1, flash de 4 Mo. Transfert de la seule application à 0x10000 par blocs de 12 Kio au maximum, 38 400 bauds. Les 89 blocs ont été acceptés, dont 85 avec confirmation explicite après écriture. Quatre blocs sans ce message avec `--skip-flashed` actif, aucune tentative de bloc en échec. La comparaison indépendante `verify-flash` sur les 1 084 752 octets a renvoyé 0. Une signature de reset ROM, les bannières MILES et ESP32 classique, puis une réponse de la carte identifiée avec distance valide de 71 mm ont été observées.

### Trois redémarrages commandés après transfert

Même méthode que sur la référence. Une requête préalable à la troisième commande de reset a expiré en attendant la ligne de statut HTTP (2 s). Aucun reset n’avait été déclenché par cette tentative. Seule la troisième commande a été reprise. Cet échec est distinct des sondes de démarrage et des 30 minutes.

| Essai | Première réponse | Première réponse valide (ms ESP32) | Publication (ms ESP32) · séquence | Mesure | Temps client (s) | Sondes sans réponse avant valeur valide |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| 1 | valide | 4 650 | 2 666 · 44 | 68 mm | 4,937 | 5 |
| 2 | valide | 4 581 | 2 677 · 44 | 66 mm | 4,869 | 5 |
| 3 | sensor_absent à 4 693 ms | 10 853 | 10 851 · 3 | 64 mm | 11,136 | 5 |

Retour à une valeur valide sur 3/3. Le troisième essai signale une distance nulle pendant l’indisponibilité. La récupération tardive est compatible avec la relance après 10 s. La première acquisition interne reste antérieure à la première valeur observée.

### Proximité et fraîcheur

Sur 70 s, 175/175 réponses strictes de `/api/sensors`, 35 publications distinctes de distance, toutes valides au statut 0 et 140 réponses répétées. Écart de séquence de 1 394 incréments. Minimum 68 mm, maximum 69 mm, moyenne 68,857 mm, médiane 69 mm et écart type population 0,350 mm. Intervalles min, médian et max de 2 028, 2 040 et 2 054 ms. Âge maximal de 2 030 ms. Latences P50, P95, P99 et max de 176,16, 296,91, 341,69 et 390,85 ms. Référence inconnue. Les deux positions avant et après correction ne sont pas garanties identiques. Aucune erreur absolue, aucun biais et aucune RMSE déduits.

Cette exécution matérielle exerce le transport normal, sans forcer une saturation du tampon Wire. L’essai des préfixes incomplets reste une injection sur doubles logiciels.

### Wi-Fi et chronologie de la coupure

La surveillance dédiée de 300 s commencée à 19 h 04 min 58 s a produit 846 réponses capteurs et 142 lectures périodiques de compteurs conformes, hors contrôles préalables. Aucun changement de démarrage, aucune reconnexion pendant cette première fenêtre. Le blocage signalé par l’opérateur a eu lieu ensuite, pendant la campagne de stabilité.

| Événement | Heure locale approximative |
| --- | --- |
| Début de la collecte de 30 min | 19 h 10 min 08,91 s |
| Blocage individuel signalé | 19 h 11 min 54 s |
| Début de la première requête expirée | 19 h 11 min 58,92 s |
| Déblocage signalé après 56 s | 19 h 12 min 50 s |
| Début du premier appel réussi après les expirations | 19 h 13 min 01,18 s |
| Réponse conforme de `/api/sensors` achevée | 19 h 13 min 02,26 s |
| Fin du premier cycle complet réussi après reprise | 19 h 13 min 02,73 s |

L’horloge monotone du client est rapprochée de l’heure de création du journal local. Les heures de manipulation ont été fournies à la seconde, sans synchronisation démontrée entre les horloges. Le retour HTTP observé est donc estimé à environ 12,3 s après déblocage, dont 1,083 s pour le premier appel réussi. Le cycle complet finit environ 12,7 s après déblocage. Le firmware a compté sept tentatives et une reconnexion, avec le même identifiant de démarrage. Le champ `connect_time_ms` est recalculé depuis le début de la dernière tentative. Il ne date pas la réassociation. L’instant précis de reprise radio et la continuité de toutes les acquisitions pendant la coupure restent inconnus.

Les publications de distance avant et après le trou passent des séquences 9 957 à 11 433 et celles du bouton de 253 à 289. Les compteurs ont progressé, sans observations HTTP des valeurs intermédiaires. Les 31 expirations sont consécutives entre +110,008 et +170,263 s (instants de départ). Elles recouvrent le blocage et le rétablissement. On ne les retire pas du bilan initial.

### Stabilité stricte avec les deux capteurs

Le collecteur strict conserve ses validations et son délai socket de 2 s. Les durées de lecture client sont enregistrées par route pour calculer les percentiles au rang supérieur sur les seules réponses conformes, en millisecondes. Aucun identifiant de carte, réseau ou démarrage n’est publié.

**Fenêtre initiale de 1 800,01 s, blocage inclus.** Code de sortie 1, 178 cycles séquentiels, 1 393/1 424 requêtes conformes. Les délais ont allongé certains cycles au-delà des 10 s prévues. Aucun redémarrage inattendu détecté. Les 175 réponses capteurs reçues présentent toutes des valeurs valides. Une publication de distance apparaît deux fois.

| Route | Succès | Échecs | P50 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/` | 174 | 4 | 186.41 | 302.89 | 972.17 | 1214.70 |
| `/api/health` | 174 | 4 | 48.42 | 90.87 | 196.14 | 240.92 |
| `/api/status` | 174 | 4 | 47.79 | 87.53 | 380.00 | 408.80 |
| `/api/ping` | 174 | 4 | 48.07 | 99.58 | 319.92 | 356.52 |
| `/api/echo` | 174 | 4 | 46.17 | 95.91 | 380.07 | 522.90 |
| `/api/telemetry` | 174 | 4 | 48.71 | 93.27 | 172.02 | 312.75 |
| `/api/capabilities` | 174 | 4 | 47.39 | 89.19 | 258.59 | 401.81 |
| `/api/sensors` | 175 | 3 | 49.27 | 101.45 | 1083.33 | 1253.04 |

**Fenêtre après reprise.** La première campagne est prolongée de 190 s à la même cadence. L’écart entre les départs du dernier cycle initial et du premier cycle supplémentaire est de 10,51 s. La prolongation seule compte 19 cycles, 152/152, code 0. En prenant tous les cycles complets depuis le premier après reprise (163 initiaux et 19 supplémentaires), on observe 182 cycles, 1 456/1 456 réponses conformes sur environ 1 821 s. Ce sous-ensemble recouvre la campagne initiale. Ne pas additionner les deux tableaux. Bilan unique des deux exécutions, 1 545/1 576. Les contrôles auxiliaires hors cycles sont exclus.

| Route | Succès | Échecs | P50 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/` | 182 | 0 | 188.69 | 300.21 | 500.46 | 1214.70 |
| `/api/health` | 182 | 0 | 46.61 | 90.87 | 196.14 | 240.92 |
| `/api/status` | 182 | 0 | 48.63 | 90.59 | 380.00 | 408.80 |
| `/api/ping` | 182 | 0 | 47.86 | 99.58 | 319.92 | 356.52 |
| `/api/echo` | 182 | 0 | 46.19 | 97.10 | 380.07 | 522.90 |
| `/api/telemetry` | 182 | 0 | 47.48 | 84.88 | 172.02 | 312.75 |
| `/api/capabilities` | 182 | 0 | 47.46 | 89.19 | 258.59 | 401.81 |
| `/api/sensors` | 182 | 0 | 48.50 | 99.82 | 349.04 | 1253.04 |

Sur les 182 cycles après reprise, chaque capteur présente 182 séquences distinctes croissantes. Bouton à zéro, âge maximal de 1 977 ms. Distance entre 68 et 71 mm, statut 0, âge maximal de 2 025 ms. Au passage entre les exécutions, les temps de fonctionnement relevés par les contrôles de statut passent de 2 207 720 à 2 211 434 ms. Aucun reset détecté et aucun changement des compteurs de reconnexion pendant la prolongation. Cette observation à cadence de 10 s ne démontre pas la livraison de chaque publication intermédiaire.
