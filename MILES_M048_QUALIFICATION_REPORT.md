# M048 · Qualification de l’API MILES v0.2.0 sur Debian 13

19 décembre 2026 · Codex · **PARTIAL** · [Preuves](MILES_M048_EVIDENCE.md) · [Déploiement et retour arrière](MILES_M048_DEPLOYMENT.md)

La chaîne ESP32 M092-Q → Wi-Fi → API locale sur Debian → SQLite → HTTP fonctionne sur le PC MILES. Les trois sources ont été acquises simultanément. Les résultats d’endurance concernent une unité systemd utilisateur transitoire, avec une base dédiée. Le PC n’a pas été redémarré en raison d’un échec antérieur du mécanisme de mise à jour A/B dont la cause reste indéterminée.

## Résultats

| Contrôle | Constat |
|---|---|
| Compatibilité | 475/475 sur Debian 13, Python 3.13.5, SQLite 3.46.1. Contrôle distinct sous WSL également réussi. |
| Connecteur | Identité attendue retrouvée, protocole de données 1.1, trois capteurs réels disponibles. |
| Dernières valeurs | 903 paires directement comparables sur 906, toutes concordantes. Trois lectures sans publication de même clé. |
| Historique et statistiques | 2 809 mesures vérifiées intégralement par HTTP et agrégats concordants. 2 822 publications au total après arrêt. |
| Déduplication | Zéro clé dupliquée en base. Aucune mesure simulée. |
| Robustesse | Péremption à valeur nulle, récupération après coupure contrôlée en 28,365 s entre détection et retour. Historique préservé après relance du serveur temporaire. |
| Actionneurs | Diagnostics IR et LED lus. Aucun nouvel essai de réception TV ou d’éclairage physique. |
| Coexistence | Services MILES et Companion actifs aux contrôles avant et après banc. Aucune intervention sur les services de Stan. |

## Endurance comparée au [banc Windows M047](MILES_M047_QUALIFICATION_REPORT.md)

| Mesure | Debian M048 | Windows M047 |
|---|---:|---:|
| Durée en secondes | 1 811,253 | 1 811,193 |
| Consultations locales réussies | 5 738/5 738 | 5 733/5 733 |
| Lectures directes réussies | 302/302 | 302/302 |
| Acquisitions du connecteur | 1 475/1 476 | 1 460/1 461 |
| Latence API P50 en ms | 2,364 | 1,267 |
| P95 en ms | 26,820 | 3,051 |
| P99 en ms | 83,282 | 4,573 |
| Maximum en ms | 92,808 | 52,313 |
| CPU moyen en % d’un cœur | 1,63 | 1,506 |
| Mémoire résidente maximale en Mio | 60,38 | 69,61 |
| Croissance logique SQLite en Kio | 524 | 528 |
| Publications uniques | 2 684 | 2 685 |
| Répétitions écartées | 1 741 estimées | 1 695 |
| Pertes détectées du flux de capteurs | 1 | 1 |
| Échecs de collecte des sorties | 2 | 0 |
| Redémarrages détectés durant l’endurance | 0 | 0 |

La latence des consultations les plus lentes a augmenté sur ce banc. Le quota CPU a effectivement ralenti le groupe de processus à plusieurs reprises. Le matériel, Python, la gestion de mémoire, les contraintes de service et la charge concurrente diffèrent. On ne peut pas attribuer cet écart à Debian seul. Aucun seuil d’acceptation de latence n’était fixé.

L’API est restée joignable pendant une perte des capteurs de 2,109 s. Elle a signalé leur indisponibilité. Deux collectes de diagnostics ont échoué indépendamment du décompte des acquisitions de capteurs. Aucune modification du code API ne se justifie par les éléments disponibles.

## Déploiement et réserves

L’opérateur a installé le service permanent le 19 décembre. Contrôle SSH du même jour sur le PC Debian, unité `miles-api-m048.service` active et activée dans multi-user.target. Le démarrage automatique après redémarrage du PC reste à vérifier physiquement. Aucun redémarrage ni aucune réinstallation pendant la finalisation.

Les 631 fichiers de production correspondent au paquet vérifié. Écoute exclusive sur la boucle locale, compte dynamique sans capacité effective, quotas CPU, mémoire et tâches confirmés dans le noyau. Les services MILES et Companion sont restés actifs aux contrôles.

Sur le service permanent, les trois séquences progressent. En 30,06 s, 25 acquisitions réussies et 45 publications supplémentaires. Les 513 lignes antérieures relues à borne fixe sont identiques. Les diagnostics indiquent une LED commandée éteinte et un IR au repos sans faute. Aucune réception TV ni illumination physique testée.

Le contrôle administrateur local transmis par l’opérateur confirme 606 publications réelles, 216 Kio logiques, intégrité SQLite correcte, aucune violation de clé étrangère et aucun doublon. Le fichier privé appartient à root en 0600. État privé 0700, base 0600. La conservation pendant l’acquisition est vérifiée. Le redémarrage du PC et la reprise de cette base après démarrage restent hors de ce contrôle.

La capacité disque et la conservation des données doivent être surveillées. L’absence de conflit sur ce banc ne garantit pas la compatibilité avec tous les usages futurs. Aucune modification du firmware classique ou S3, de l’ISO, des services existants ou de la base personnelle. Aucun travail M094 intégré.
