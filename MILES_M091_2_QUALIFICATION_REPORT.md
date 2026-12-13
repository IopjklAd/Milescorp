# MILES — Qualification M091.2

Branche `feature/miles-firmware-v0.1.0` · ESP32 classique · 12 et 13 décembre 2026

**PARTIAL.** Application vérifiée intégralement sur la carte. Les huit routes HTTP ont passé le contrôle strict avec un seul Content-Type par réponse (64/64). Deux connexions préalables ont expiré. Bouton seul validé pour trois appuis et trois relâchements. Le VL53L3CX a produit des mesures réelles et a repris après redémarrage. Exactitude et absence de cible non établies. Avec les deux capteurs, 959/959 réponses conformes pendant les appuis. Sur 30 minutes, 1 439/1 440 requêtes conformes. Un délai dépassé sur `/api/ping`. Aucun redémarrage détecté. Reconnexion Wi-Fi confirmée sans redémarrage après déblocage MAC, puis 120/120 réponses HTTP conformes.

Référence de départ `6f44fef9292dbe3c5e572e180836d8999948ea81` vérifiée localement et sur GitHub. Inscription de la tâche dans le commit `896f47d32f409a97aa63d7aede798b81cec7b513`.

## Correction d’unicité HTTP

Les handlers posaient Content-Type manuellement avant d’appeler WebServer::send. Dans le core ESP32 4.0.0, send prépare la réponse avec _prepareHeader, qui ajoute déjà Content-Type. Le double natif précédent masquait le défaut en stockant les en-têtes dans une map à clé unique et en omettant l’ajout automatique par send. Les 12 poses manuelles ont été supprimées en conservant les arguments de send et les corps de réponse. [RFC 9110 §8.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.3)

Le double conserve désormais plusieurs lignes portant le même nom et simule l’ajout du core. Avant la correction, les 99 assertions HTTP historiques passaient et les 31 nouvelles assertions d’unicité échouaient. Après correction, le banc HTTP passe 130/130. Les huit routes, les réponses d’erreur et les routes inconnues sont incluses. Le collecteur physique exige une seule ligne Content-Type, refuse les valeurs fusionnées avec une virgule et vérifie le média attendu.

## Régression et compilation

Les neuf campagnes rejouent les **335 vérifications de référence** et les **31 assertions d’unicité** ajoutées, pour **366 réussites et zéro échec**. Les 17 spécifications historiques indépendantes sont incluses dans ce total. Les **12 tests synthétiques du collecteur** sont distincts et passent également, dont quatre tests nouveaux sur les en-têtes.

La compilation privée a réutilisé la configuration validée en M091.1. Flash 1084519 / 1310720 octets. RAM statique 61684 / 327680 octets. Image applicative de 1084672 octets. Les deux partitions d’application mesurent 1 310 720 octets. Les valeurs Wi-Fi, empreintes privées et binaires sont conservés hors dépôt.

## Mesures matérielles

- Avant écriture, le firmware M091.1 joignable a annoncé le même ESP32-D0WD-V3, code de révision 301, et deux Content-Type sur /api/status.
- Intégrité de l’image privée avant transfert · SHA-256 local vérifié sur l’image applicative de 1084672 octets.
- Même ESP32-D0WD-V3 révision 3.1 et flash de 4 Mo identifiés sur COM6 après passage manuel en mode BOOT. Identifiant matériel comparé localement.
- Le 13 décembre 2026, fin du transfert à 38 400 bauds depuis 0x10000. Comparaison indépendante des 1 084 672 octets par `verify-flash` réussie (code 0). Une ligne de reset ROM et les signatures de démarrage MILES et ESP32 classique ont été observées sur 12 secondes.
- Deux tentatives initiales de connexion HTTP ont expiré avant la collecte. La carte a ensuite répondu au réseau local avec une identité conforme à celle du chargeur. Aucune cause établie pour les deux délais.
- Sur 16 secondes, huit cycles complets, 64 réponses conformes, aucun redémarrage détecté. Le correctif du double Content-Type est confirmé sur le matériel dans ce périmètre.
- Distance indisponible sur les huit observations sans valeur inventée. L’entrée bouton à zéro ne prouve pas la présence du bouton.

### Bouton seul · PASS sur les gestes observés

Au repos, 20 réponses conformes sur 20. Sur les 90,01 secondes de capture active, 664 réponses conformes sur 664, 48 publications consécutives et six transitions correspondant aux trois appuis et relâchements confirmés. Aucun redémarrage détecté. À état constant, publication toutes les 2 000 à 2 014 ms. Âge maximal de 1 999 ms. Aucune transition parasite publiée. Le seuil de filtrage de 50 ms reste à distinguer de la résolution HTTP. La latence maximale observée sur /api/sensors atteint 1 503,49 ms (P95 de 270,51 ms).

### VL53L3CX seul · qualification partielle

Six captures strictes ont produit 544 réponses conformes sur 547. Les trois échecs sont des délais HTTP dépassés. Pour la cible estimée à moins de 10 cm, la médiane des 17 publications valides est de 60 mm. Pour la cible estimée entre 20 et 30 cm, elle est de 297 mm sur 18 publications valides. Les références approximatives permettent de décrire la répétabilité observée. Elles ne permettent pas de chiffrer l’exactitude.

Après un redémarrage commandé, le capteur a d’abord été signalé absent à 10,38 s puis une mesure valide a été relevée à 19,47 s. Lors de l’essai à environ 1 m, 96 réponses sur 100 indiquent correctement une valeur indisponible pour mesure invalide. Les quatre distances acceptées de 45 à 131 mm sont incohérentes avec la position estimée. Ni la surface détectée ni l’absence de cible ne sont établies. Avant toute conclusion sur la portée, reprendre avec une cible mate, un champ dégagé et des distances mesurées depuis la face optique.

### Fonctionnement simultané · 13 décembre 2026

Sur deux minutes, les trois appuis et les trois relâchements ont été observés dans les 959 réponses strictes de `/api/sensors`. Pendant chaque maintien, le télémètre a publié au moins une acquisition valide. Aucune interruption de publication attribuable aux appuis n’est visible dans cette fenêtre.

### Stabilité HTTP sur 30 minutes · PARTIAL

Les 180 cycles sur les huit routes ont duré 1 800,01 s. Le collecteur strict a renvoyé le code 1 à cause d’un dépassement du délai de 2 s sur `/api/ping`. Les 1 439 réponses acceptées respectent l’unicité de Content-Type et les contrôles de leur route. Aucun redémarrage détecté. Aucun élément ne permet d’attribuer cet échec au firmware ou au réseau.

Les deux capteurs sont valides sur 180/180 relevés. La variation de distance de 22 à 189 mm inclut un changement de scène confirmé par l’opérateur. Cette campagne vérifie la continuité aux instants observés. Elle ne démontre ni une distance constante ni la réception de chaque publication intermédiaire.

### Reprise Wi-Fi après filtrage MAC · PASS sur cet essai

Après la campagne de stabilité, l’opérateur a bloqué puis débloqué la carte par filtrage MAC. Le firmware a enregistré neuf tentatives et une reconnexion. L’identifiant de démarrage est resté inchangé et le temps de fonctionnement a continué de progresser. Après rétablissement, les huit routes ont fourni 120 réponses conformes en 30 s. Les deux capteurs sont restés valides sur les 15 relevés. La durée du blocage et le délai entre le déblocage et la reprise ne sont pas mesurés. Cet essai distinct ne modifie pas le bilan des 30 minutes.

## Limites et risque I²C

Le pull-up rend indiscernables un bouton débranché et un bouton relâché sur cette entrée. Le code de transport borne la charge à 254 octets pour un tampon I²C configuré à 256 octets, adresse de registre comprise. Si Wire met néanmoins moins d’octets en tampon, le wrapper signale l’erreur mais endTransmission(true) peut encore transmettre le préfixe. Le scénario est couvert par le double de bus dans les 63 vérifications de transport étendu. Le risque reste ouvert. Aucune panne électrique ni interruption de câble sous tension n’a été provoquée pour le reproduire.

[Preuves expurgées](MILES_M091_2_EVIDENCE.md) · [Contexte et mesures M091.1](MILES_M091_HARDWARE_QUALIFICATION_REPORT.md)
