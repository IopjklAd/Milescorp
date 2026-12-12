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
- Même ESP32-D0WD-V3 révision 3.1 et flash de 4 Mo identifiés sur COM6 après passage manuel en mode BOOT. Identifiant matériel comparé localement.
- Écriture limitée à la partition applicative à partir de 0x10000, à 38 400 bauds. Les 12 premiers blocs de 24 Kio ont été acceptés, soit 294 912 octets. Le bloc 0x58000 reste à contrôler.
- Aucun résultat de vérification globale de l’image, de démarrage ou de connexion Wi-Fi après cette écriture partielle.
- Aucun essai HTTP physique M091.2, ni bouton seul, ni VL53L3CX seul, ni essai simultané, ni interruption Wi-Fi contrôlée, ni campagne de stabilité. Les mesures de M091.1 ne valident pas le correctif.

### Transfert physique interrompu

Le mode automatique a renvoyé 0x13. Après intervention manuelle, le contrôle d’identité et le SHA-256 local ont autorisé le transfert. Sur les 12 blocs acceptés, 10 ont émis une confirmation de vérification après écriture. Pour 0x16000 et 0x3a000, esptool a terminé avec le code 0 sans ce message, avec l’option --skip-flashed active.

| Adresse | Premier essai | Deuxième essai |
| --- | --- | --- |
| 0x2e000 et 0x3a000 | Flux série interrompu, code 2 | Accepté, code 0 |
| 0x40000 | Liaison flash non confirmée, code 2 | Vérifié |
| 0x58000 | Fin des données série, code 2 | Aucune donnée reçue, code 2 |

Après l’arrêt, aucune synchronisation sans reset à 38 400 et 115 200 bauds. La cause physique des interruptions reste indéterminée. Recontrôler le bloc interrompu avec --skip-flashed et contrôler toute l’image par verify-flash avant de conclure.

Les journaux bruts, la configuration, les empreintes des binaires privés et les identifiants réseau restent hors Git.

[Rapport M091.2](MILES_M091_2_QUALIFICATION_REPORT.md)
