# M048 · Preuves expurgées du 19 décembre 2026

[Rapport](MILES_M048_QUALIFICATION_REPORT.md) · [Déploiement et retrait](MILES_M048_DEPLOYMENT.md)

## Provenance et isolation

- Branche `feature/miles-api-v0.2.0-sensors`, HEAD et distant à [67ac12b](https://github.com/IopjklAd/Milescorp/commit/67ac12b6c96785e3a569d65cd94babede0f98b91) à l’ouverture. Aucun changement de MILES_API entre [M046.1](https://github.com/IopjklAd/Milescorp/commit/8fe0653b96df385b046f419bd0577076cbd74ea4) et ce HEAD. [M092-Q](https://github.com/IopjklAd/Milescorp/commit/c12343946317b065c42ccec8c408662878ed7911) suivi du rapport a337d79. Identification compatible par HTTP, sans lecture de flash.
- Archive contrôlée sur Debian par SHA-256 `62f5ba21171205ddd66e68deb4856efee7c38f233b2cd6ac0cb75ce0ec3e5e76`. Code et tests suivis uniquement. Identité de carte et adresse transmises séparément par SCP avec contrôle strict des clés. Dossier privé 0700, fichier SQLite de banc 0600. Aucune base personnelle transférée.
- Premier contact SSH expiré. Connexion ensuite établie à l’adresse confirmée par l’opérateur, compte et nom d’hôte attendus, authentification par clé et contrôle strict des clés déjà connues. Aucune clé ajoutée ou remplacée.
- Debian GNU/Linux 13 trixie x86_64, noyau 6.12.122+deb13-amd64, systemd 257. SSD NVMe non rotatif de 119,2 Gio, racine de 26 Gio avec 23 Gio libres. RAM de 6,7 Gio dont 6,2 disponibles au contrôle. Accès à l’ESP32 par Ethernet côté PC et Wi-Fi côté carte. Pas de mesure du signal radio.
- Quatorze unités MILES répertoriées avant M048. Les services miles et miles-companion étaient actifs, avec les mêmes heures d’activation et zéro redémarrage automatique au contrôle de fin de banc. miles-ab-auto était déjà en échec depuis 07 h 06 CET, code 1. Le contrôleur peut retourner ce code dans plusieurs cas. Aucune entrée du journal de cette unité visible au compte de test. Cause non établie. Aucune exécution manuelle du contrôleur ni modification du système A/B.

## Qualification logicielle

| Environnement isolé | Historique | M046 | M046.1 | Total |
|---|---:|---:|---:|---:|
| Ubuntu WSL 26.04.1, Python 3.14.4 | 325 en 4,844 s | 103 en 3,09 s | 47 en 0,59 s | 475/475 |
| PC Debian 13, Python 3.13.5 | 325 en 6,088 s | 103 en 4,43 s | 47 en 0,85 s | 475/475 |

SQLite 3.46.1 dans les deux cas. Deux avertissements par suite pytest complémentaire sur Debian, 183 et 66 sous WSL. Les totaux ne sont pas cumulés. Le premier export WSL omettait tests/test_sensor_models.py, ce qui a empêché la collecte de 52 contrôles et donné 273/325. Le répertoire temporaire a disparu lors de l’arrêt de WSL. Relance depuis une archive complète dans un nouveau venv. Sur Debian, passage à un fichier de contraintes régulier après échec d’ouverture de /dev/fd/63 par pip. Contrôles pip check réussis pour les environnements de test et d’exécution. Aucune correction de production nécessaire.

## Manipulations physiques sur le service utilisateur temporaire

- ESP32 identifié depuis les deux PC, version 0.1.0-dev.2, contrat 1.1, bouton 26, XSHUT 25 et test de volume actif. Les trois sources répondaient. Aucun ordre IR transmis par le collecteur.
- Intervalle de 7 s, dernière mesure du bouton 1591 valide à 0, puis stale avec valeur nulle. Diagnostics également périmés. Séquence 1595 de nouveau valide à 0. Six publications avant arrêt. Relance systemd avec le même fichier à intervalle de 1 s, neuf lignes vérifiées via HTTP dont les six anciennes.
- Coupure MAC confirmée par l’opérateur. Détection à 10:01:54,290 UTC puis retour à 10:02:22,655 UTC, soit 28,365 s. Heure exacte du déblocage inconnue. Quatre échecs du connecteur, délai de reprise plafonné à 8 s, cinq expirations de connexion directe. Sur 84,813 s, 553/553 consultations locales et 12/17 lectures directes réussies. 24 réponses indisponibles par capteur, aucune mesure inventée. Même démarrage après reprise.

## Endurance du banc Debian

10:02:39,097 à 10:32:50,351 UTC, 1 811,253 s monotones. Bornes SQLite 123 à 2 807. Serveur Uvicorn local à processus unique, sous systemd utilisateur. CPUQuota 15 %, MemoryMax 256 Mio et TasksMax 64. Aucun redémarrage du processus ni changement de démarrage de la carte détecté. La préparation du paquet de production dans un venv distinct s’est déroulée en partie pendant cette fenêtre.

| Flux | Réussite | P50 ms | P95 ms | P99 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| API locale | 5 738/5 738 | 2,364 | 26,820 | 83,282 | 92,808 |
| Sonde ESP32 directe | 302/302 | 149,775 | 267,881 | 281,912 | 295,331 |
| Connecteur capteurs | 1 475/1 476 | — | — | — | — |

Sous `/api/v1/sensors`, 604 lectures chacune de connector/status, connector/actuators et des trois dernières mesures. 302 lectures chacune de la racine, availability, telemetry, des trois fiches et des trois historiques limités à 3. Une réponse explicite d’indisponibilité est une réponse HTTP réussie. Temps HTTP local hors contrôle SQL, lecture directe avec décodage. Médiane puis rang supérieur pour P95 et P99. Le décodeur est commun avec le connecteur. Les temporisations internes du connecteur ne sont pas chronométrées par ces sondes.

| Capteur | Publications valides | Valeurs | Âge max à l’ingestion | Identiques après rapprochement | Sans clé commune |
|---|---:|---:|---:|---:|---:|
| Bouton | 898 | 0 | 1 813 ms | 301 | 1 |
| VL53L3CX | 887 | 6 à 12 mm | 1 490 ms | 301 | 1 |
| PIR | 899 | 0 et 1 | 1 442 ms | 301 | 1 |

Aucun écart de valeur ou de validité sur 903 paires de même démarrage, capteur, séquence et instant. Trois instantanés sans correspondance. Aucun geste P26 ni test métrologique demandé pendant cette endurance. Sur les dernières valeurs, 603 réponses valides et une indisponible par capteur. Les 302 lectures moins fréquentes de disponibilité indiquaient trois capteurs en ligne.

- Compteurs du connecteur en début et fin de fenêtre, succès 64 → 1 539, échecs 4 → 5, insertions 117 → 2 801, erreurs d’actionneurs 0 → 2. Les trois capteurs sont restés déclarés en ligne sur les trames acceptées selon le journal des états. 4 425 observations déduites de ces trames, 2 684 insertions, 1 741 répétitions écartées par différence.
- Échecs d’actionneurs repérés à +498,657 s et +1 441,827 s. Un timeout de capteurs détecté à 10:11:00,038 UTC, reprise à 10:11:02,147 UTC, soit 2,109 s. Les diagnostics ont fourni 598 instantanés disponibles, quatre en attente et deux expirés. Sur les 598, LED commandée éteinte, IR 0/0, sans faute et réception inconnue. Aucune validation physique de la LED ou d’une réception TV.
- Mesures /proc du processus API toutes les secondes environ. Temps CPU de 2,34 à 31,84 s en 1 810,04 s, soit 1,63 % d’un cœur. RSS entre 61 169 664 et 63 315 968 octets. Avant arrêt, 448 périodes avec limitation CPU sur 10 831 et 24,847 s cumulées de limitation pour la durée de cette instance, préparation comprise.
- SQLite de 29 à 160 pages de 4 096 octets, croissance logique de 524 Kio. Base et fichiers auxiliaires de 1 688 440 à 4 849 456 octets aux bornes de la série système.
- Relecture paginée exacte de 928 distances, 940 états du bouton et 941 mouvements, soit 2 809 mesures. Agrégats concordants. Après arrêt contrôlé, 2 822 publications réelles dont 13 postérieures à la relecture. Aucun doublon par démarrage, capteur, époque et séquence. Aucune ligne dans sensor_readings, 945 lignes de métadonnées PIR, integrity_check ok et aucune violation de clé étrangère. La boucle SSH de surveillance s’est terminée avec le code 1 lorsque l’unité temporaire a été arrêtée explicitement. Les collecteurs ont terminé avec le code 0.

## Service permanent

Contrôle du paquet de 631 fichiers réussi par l’installateur en mode --check sans privilège. Validation syntaxique par systemd-analyze verify sur une copie de contrôle pointant vers le Python système, l’exécutable définitif du venv sous /opt n’étant pas installé. Le modèle publié reste sans adresse privée. La validation de cette copie ne prouve pas l’exécution du service permanent.

Le paquet et la configuration privée de préparation sont sur le PC Debian. L’installation permanente est autorisée. Le compte SSH exige une authentification sudo interactive. À 10 h 37 UTC, systemd indique encore LoadState=not-found, ActiveState=inactive et aucun processus à l’écoute sur le port dédié. Aucun lancement automatique vérifié. Le serveur utilisateur du banc a été arrêté. Une intervention locale reste nécessaire avant de contrôler la mise en service permanente.
