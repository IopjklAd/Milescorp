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


**PARTIAL.** Le défaut de tampon I²C a été reproduit puis corrigé sur les doubles. Les 377 contrôles natifs et les 12 tests synthétiques du collecteur passent. La compilation propre réussit. La carte a été testée sous M091.2. Le téléversement M091.3 attend l’autorisation explicite. Les essais physiques du correctif et les 30 minutes finales restent à réaliser. La métrologie exige une référence mesurée.
