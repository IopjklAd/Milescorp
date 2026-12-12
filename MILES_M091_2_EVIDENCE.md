# MILES — Preuves expurgées M091.2

Le banc actualisé a reproduit les 31 doublons sur le code précédent (serveur inchangé, code 1 du validateur). Les 99 assertions historiques de cette exécution sont réussies. Les résultats après correction ci-dessous proviennent du lanceur natif exécuté sur le worktree puis du collecteur physique strict lorsque la carte était disponible.

| Banc natif | Réussies | Échouées |
| --- | ---: | ---: |
| json | 16 | 0 |
| spec | 17 | 0 |
| button | 10 | 0 |
| manager | 42 | 0 |
| pilot | 42 | 0 |
| transport | 34 | 0 |
| extended | 63 | 0 |
| http | 130 | 0 |
| integration | 12 | 0 |

Collecteur Python · 12/12 tests synthétiques. Build privé · code 0, image de 1084672 octets, 1084519 octets de Flash et 61684 octets de RAM statique.

## Observations matérielles

- Avant écriture, le firmware M091.1 joignable a annoncé le même ESP32-D0WD-V3, code de révision 301, et deux Content-Type sur /api/status.
- Intégrité de l’image privée avant transfert · SHA-256 local vérifié sur l’image applicative de 1084672 octets.
- Vérification indépendante de l’application écrite · résultat positif absent.
- Démarrage du binaire M091.2 non observé.
- L’unicité physique de Content-Type et le Wi-Fi restent à confirmer.
- Essais physiques bouton seul, VL53L3CX seul et fonctionnement simultané en attente.

Les journaux bruts, la configuration, les empreintes des binaires privés et les identifiants réseau restent hors Git.

[Rapport M091.2](MILES_M091_2_QUALIFICATION_REPORT.md)
