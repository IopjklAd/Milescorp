# MILES — Qualification M091.2

Branche `feature/miles-firmware-v0.1.0` · ESP32 classique · 12 décembre 2026

**PARTIAL.** Le téléversement autorisé a été interrompu après 21 blocs de 24 Kio acceptés. **Application incomplète, démarrage non garanti.** Reprise en mode BOOT à partir de `0x8e000` après contrôle de la carte et du binaire. Vérification intégrale, Wi-Fi, HTTP strict, capteurs et stabilité de 30 minutes en attente.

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
- Écriture limitée à la partition applicative à partir de 0x10000, à 38 400 bauds. Les 21 premiers blocs de 24 Kio ont été acceptés, soit 516 096 octets. Le bloc 0x8e000 reste à contrôler.
- Aucun résultat de vérification globale de l’image, de démarrage ou de connexion Wi-Fi après cette écriture partielle.
- Aucun essai HTTP physique M091.2, ni bouton seul, ni VL53L3CX seul, ni essai simultané, ni interruption Wi-Fi contrôlée, ni campagne de stabilité. Les mesures de M091.1 ne valident pas le correctif.

## Limites et risque I²C

Le pull-up rend indiscernables un bouton débranché et un bouton relâché sur cette entrée. Le code de transport borne la charge à 254 octets pour un tampon I²C configuré à 256 octets, adresse de registre comprise. Si Wire met néanmoins moins d’octets en tampon, le wrapper signale l’erreur mais endTransmission(true) peut encore transmettre le préfixe. Le scénario est couvert par le double de bus dans les 63 vérifications de transport étendu. Le risque reste ouvert. Aucune panne électrique ni interruption de câble sous tension n’a été provoquée pour le reproduire.

[Preuves expurgées](MILES_M091_2_EVIDENCE.md) · [Contexte et mesures M091.1](MILES_M091_HARDWARE_QUALIFICATION_REPORT.md)
