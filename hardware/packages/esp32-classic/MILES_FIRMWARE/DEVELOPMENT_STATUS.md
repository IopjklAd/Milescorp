# MILES_FIRMWARE - Development checkpoint

Date: 2026-12-12
Version: 0.1.0-dev.1
Target: esp32:esp32:esp32
Status: SOFTWARE QUALIFICATION PASSED - development candidate

## Verified build

Independent clean compilation, step 79.
Arduino CLI 1.6.0.
ESP32 core 4.0.0.
Compile exit code: 0.

Flash: 1084975 / 1310720 bytes.
Static RAM: 61692 / 327680 bytes.

Reference binary SHA256:
C614E748B3824BD474300E97983EBFD562496DE799E33FD9AE846E64EC4AA12B

The binary is intentionally not tracked.

## Changes

- Startup I2C initialization order corrected.
- Legacy dataIsReady boolean semantics restored.
- HTTP error JSON serialization corrected.
- Freshness threshold harmonized.
- Boot identifier generated once per session.
- Local PWFusion VL53L3C 1.0.0 driver integrated.
- I2C transport checks and ST error propagation improved.
- Original upstream licenses retained.
- Global Arduino library left unchanged.

## Tests

Previous native test reports:
- JSON production helpers: 16/16 passed.
- Independent behavioral specifications: 17/17 passed.

These results precede the latest driver modifications.
They do not qualify the current production modules.

## Remaining work at the historical checkpoint

- Propagate actual ST initialization and readiness errors.
- Expose native per-target RangeStatus.
- Complete non-blocking ranging state machine.
- Improve sensor availability and recovery semantics.
- Correct button freshness.
- Verify uptime and timestamp rollover.
- Update and verify HTTP sensor contract.
- Test actual production modules.
- Generate coverage and qualification runner.
- Perform hardware validation.

No upload or physical validation performed.
Historical OpenCode reports are retained locally but are
not authoritative qualification evidence.

## Pre-publication verification - Step 82

- Firmware files: 103.
- Forbidden files detected: 0.
- Potential secret pattern matches: 0.
- Secret scan is heuristic, not exhaustive.
- JSON production helper tests: 16/16 passed.
- Independent logic tests: 17/17 passed.
- Native compiler warnings: 3.
- ESP32 clean build: exit 0.
- Flash: 1084975 / 1310720 bytes.
- Static RAM: 61692 / 327680 bytes.
- Local driver compilation confirmed.

Step 82 binary SHA256:
E560258BAFB7D7F09698EE020DD92DC04E8C9161E506AF94079C3DCC2918845C

Binary hash differs from step 79.
Identical binary reproducibility is not established.

At step 82, this checkpoint remained NOT QUALIFIED.
No physical validation or upload performed.
Production driver and manager tests remain outstanding.

## Qualification 88.12–89 et publication M090

Le firmware ESP32 classique `0.1.0-dev.1` est un candidat de développement qualifié dans le périmètre des tests natifs et de la compilation. La validation matérielle reste à réaliser.

La qualification couvre les gestionnaires du bouton et du capteur VL53L3CX, le transport ST, les helpers JSON, les routes HTTP et le parcours capteurs vers HTTP avec des périphériques simulés. Le lanceur a rejoué les neuf campagnes. Les 335 vérifications réussies incluent 17 spécifications historiques indépendantes. Les deux builds de qualification ont réussi pour `esp32:esp32:esp32`. Les binaires applicatifs avaient la même taille et des empreintes différentes.

- [Rapport de qualification](../../../../MILES_QUALIFICATION_REPORT.md)
- [Rapport M090](../../../../MILES_M090_PUBLICATION_REPORT.md)
- [Preuves de qualification expurgées](../../../../MILES_QUALIFICATION_EVIDENCE.md)
- [Lanceur PowerShell et sources des bancs](../native_qualification/README.md)

## M091 · Qualification matérielle partielle

L’ESP32 classique a été identifié et le build privé a réussi. Le téléversement a vérifié trois images de démarrage avant un échec de transmission de l’application. Le démarrage de M091, la connexion Wi-Fi, les mesures des capteurs et la campagne de stabilité restent à vérifier. Le niveau de qualification logicielle M090 est conservé.

- [Rapport M091](../../../../MILES_M091_HARDWARE_QUALIFICATION_REPORT.md)
- [Preuves M091 expurgées](../../../../MILES_M091_EVIDENCE.md)
- [Scripts matériels](../hardware_qualification/README.md)

## M091.1 · Matériel ESP32 partiellement qualifié

Le firmware avec la configuration Wi-Fi locale a été écrit et vérifié sur l’ESP32 classique. Le démarrage et le réseau ont été observés. Les huit routes répondent, avec un défaut de doublon Content-Type conservé au registre. Le rapport détaille les essais physiques et la durée de stabilité réellement exécutés.

- [Rapport M091 et reprise M091.1](../../../../MILES_M091_HARDWARE_QUALIFICATION_REPORT.md)
- [Preuves expurgées](../../../../MILES_M091_EVIDENCE.md)

## M091.2 · Correctif Content-Type et qualification PARTIAL

Le serveur laisse le core WebServer produire l’unique Content-Type. Le rejeu natif a réussi 366 vérifications et le collecteur 12 tests synthétiques. Application vérifiée intégralement sur la carte. Les huit routes HTTP ont passé le contrôle strict avec un seul Content-Type par réponse (64/64). Deux connexions préalables ont expiré. Bouton seul validé pour trois appuis et trois relâchements. Le VL53L3CX a produit des mesures réelles et a repris après redémarrage. Exactitude et absence de cible non établies. Avec les deux capteurs, 959/959 réponses conformes pendant les appuis. Sur 30 minutes, 1 439/1 440 requêtes conformes. Un délai dépassé sur `/api/ping`. Aucun redémarrage détecté. Reconnexion Wi-Fi confirmée sans redémarrage après déblocage MAC, puis 120/120 réponses HTTP conformes.

- [Rapport M091.2](../../../../MILES_M091_2_QUALIFICATION_REPORT.md)
- [Preuves expurgées](../../../../MILES_M091_2_EVIDENCE.md)

## M091.3 · Métrologie et fiabilité

**PARTIAL.** Le défaut de tampon I²C a été reproduit puis corrigé sur les doubles. Les 377 contrôles natifs et les 12 tests synthétiques du collecteur passent. La compilation propre réussit. Application M091.3 téléversée et vérifiée intégralement. Trois redémarrages contrôlés avec retour des mesures, dont une indisponibilité transitoire. La campagne de 30 minutes inclut la coupure MAC et 31 expirations sur 1 424 requêtes. Après reprise, 1 456/1 456 réponses conformes sur plus de 30 minutes, prolongation comprise. La métrologie exige une référence mesurée.

[Rapport M091.3](../../../../MILES_M091_3_QUALIFICATION_REPORT.md) · [Preuves](../../../../MILES_M091_3_EVIDENCE.md)


## M092 · 13 décembre 2026 · Candidat 0.1.0-dev.2

**PARTIAL**. Profil complet compilé pour ESP32 classique avec configuration d’exemple. Trois entrées, diagnostic LED et IR, contrat HTTP 1.1. 433 contrôles natifs et 18 tests synthétiques du collecteur réussis. Aucun essai physique M092. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md) · [Preuves](../../../../MILES_M092_EVIDENCE.md).

## M092-A · Audit hors émission

PIR Grove 101020793, LED verte 220 Ω, bouton R1381B, Grove IR 101020026. [Plan conditionnel](../hardware_qualification/M092_PINOUT.md) et [encodage LG](../hardware_qualification/M092_HTTP.md). Banc de périphériques 25/25. Aucune modification fonctionnelle ni manipulation physique. M092 reste PARTIAL.

## M092-B · 14 décembre 2026

SEN0378 confirmé par l’opérateur. [Plan et étapes hors tension](../hardware_qualification/M092_PINOUT.md) actualisés. Aucune modification du firmware. Réserves sur GPIO16 et la capacité du rail 3V3 avant démarrage.

## M092-C · 14 décembre 2026

**PARTIAL**. Candidat 0.1.0-dev.2 installé et vérifié sur ESP32 classique. Neuf routes accessibles, 1 697/1 698 requêtes conformes. Trois entrées présentes. Les 709 observations du télémètre sont invalides et masquées. Stabilisation PIR observée. Bouton et PIR au repos. Restent les stimuli confirmés, la reprise après interruption Wi-Fi individuelle, l’IR et les 30 minutes sur banc complet. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md) · [Preuves](../../../../MILES_M092_EVIDENCE.md).

## M092-D · 14 décembre 2026

**PARTIAL**. Trois appuis et relâchements, cycles PIR, LED confirmée visuellement et reprise après blocage Wi-Fi individuel. Médianes de 100 et 214 mm vers 10 et 20 cm après positionnement. Premier palier intermédiaire exclu après correction de la cible par l’opérateur. Alternance à étudier vers 27 cm. IR et stabilité à cinq périphériques en attente. [Preuves](../../../../MILES_M092_EVIDENCE.md).

## M092-E · 15 décembre 2026

**PARTIAL**. Profil portable P25 installé le 14 décembre. Signalement d’un bouton à zéro le 15 décembre. Le diagnostic de télémétrie est compilé et vérifié hors carte. 466/466 tests natifs par profil et 19/19 tests synthétiques. Aucun nouveau téléversement à ce stade. Qualification du bouton, réception LG et stabilité du montage complet en attente. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-F · 15 décembre 2026

**PARTIAL**. Diagnostic P25 installé et vérifié. Réaction LED au PIR rétablie sur P13. Bouton en échec, zéro front brut sur GPIO5 au terme de 10 664 lectures malgré les appuis. Réception LG et stabilité complète en attente. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-G · 15 décembre 2026

PARTIAL. Variante bouton P26 et XSHUT P25 compilée, GPIO5 par défaut conservé. 466/466 contrôles par profil et 19/19 tests du collecteur. Installation et comparaison physique en attente. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-H · 15 décembre 2026

PARTIAL. Application P26 installée et vérifiée intégralement. 1 380 requêtes réussies, aucun front observé. Appuis à confirmer avant l’essai TV et la stabilité complète. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-I · 16 décembre 2026

PARTIAL. Sur GPIO26, un appui sans transition avant isolement, puis trois cycles réussis avec le bouton seul. Aucun changement de firmware. Les capteurs restent à réintégrer pour vérifier la reproductibilité. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-J · 16 décembre 2026

PARTIAL. Remontage sans IR. Neuf routes accessibles, PIR et télémètre actifs. Appuis sur P26 et observation de la LED à confirmer après remontage. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-K · 16 décembre 2026

PARTIAL. Appui confirmé sans changement brut sur le montage réassemblé. Banc d’intégration renforcé, 473 contrôles réussis par profil. Cause encore indéterminée. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-L · 16 décembre 2026

PARTIAL. Trois appuis sans transition sur P26 avec le télémètre retiré. Le collecteur strict a accepté 1 425 réponses. Aucun changement de programme. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-M · 16 décembre 2026

PARTIAL. Les trois appuis confirmés avec la LED n’ont produit aucune transition. Seconde série bouton seul en attente de confirmation des gestes. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-N · 17 décembre 2026

PARTIAL. Trois appuis sur trois le 17 décembre avec le bouton seul. Échecs intermittents antérieurs conservés, dont un cycle supplémentaire. Écart de lecture maximal de 514 ms observé. Remontage à vérifier avant la réception TV et la stabilité. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-O · 17 décembre 2026

M092-O installé et vérifié. PASS pour la LED indépendante du PIR et quatre cycles confirmés avec les capteurs. M092 reste PARTIAL, réception LG et stabilité du montage complet à vérifier. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-P · 18 décembre 2026

PARTIAL. Éclair IR observé sur le banc, TV sans réaction. LED signalée inopérante. Stabilité FAIL, redémarrage inattendu puis perte de contact, 2 531 réponses sur 3 030 après mise en service. [Rapport](../../../../MILES_M092_QUALIFICATION_REPORT.md).

## M092-P · Rectificatif du 18 décembre 2026 · Modifié-par Codex

L’opérateur confirme que la batterie de la BreadVolt était épuisée lors de la perte finale de contact. Le premier redémarrage reste inexpliqué. Conserver les échecs et reprendre les 30 minutes sur alimentation continue avec journal série. Verdict global PARTIAL.

## M092-Q · 18 décembre 2026 · Modifié-par Codex

M092-Q · Profil local P26 à appui simple compilé et vérifié. 481 contrôles natifs réussis pour chacun des trois profils. Téléversement et essai réel en attente. M092 reste PARTIAL.

## M092-R · 18 décembre 2026 · Modifié-par Codex

PASS Volume + sur LG 49LF5400-ZB. Application intégralement vérifiée, 12 cycles et 12 commandes, volume de 0 à 12. M092 reste PARTIAL pour la stabilité, la LED et la métrologie.
