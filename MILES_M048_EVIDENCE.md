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

### Vérification après installation · 19 décembre 2026

À 10 h 37 UTC, le premier relevé précédait l’installation. L’opérateur a ensuite confirmé la vérification des empreintes, 631 fichiers validés et le message M048 ACTIVE ENABLED. Les contrôles suivants concernent la nouvelle base permanente, distincte du banc arrêté. Les 475 contrôles logiciels et les 30 minutes de M048 n’ont pas été répétés.

**Contrôle SSH en lecture seule.** Clé d’hôte vérifiée strictement. Démarrage du processus à 16 h 42 min 17 s UTC. Unité chargée, active, running et enabled avec lien dans multi-user.target. Même processus aux contrôles, aucun redémarrage automatique. Unité utilisateur de banc inactive. Écoute TCP uniquement sur 127.0.0.1:18471. L’unité installée correspond au modèle avec la seule IPv4 privée attendue ajoutée au filtre. Aucun complément d’unité, aucun rechargement en attente. L’efficacité du filtrage de paquets n’a pas été testée par injection de trafic.

- Les 631 fichiers du paquet ont été comparés octet par octet aux fichiers installés. Tous appartiennent à root et aucun n’est modifiable par le groupe ou les autres utilisateurs. Répertoire applicatif 0755, app/main.py et unité 0644. Répertoire de configuration 0700 root.
- Compte dynamique non privilégié, masque 0077, capacités effectives nulles, NoNewPrivs actif et filtre seccomp en mode 2 selon /proc. systemd indique ProtectSystem strict, ProtectHome, PrivateDevices, PrivateTmp, restrictions des espaces de noms et des familles de sockets à AF_INET et AF_UNIX. Plafond de 536 870 912 octets par fichier.
- Valeurs lues dans le groupe de contrôle du noyau, cpu.max de 15 000 sur 100 000 µs, memory.max de 268 435 456 octets, pids.max de 64. Relevé ponctuel de 53 633 024 octets et deux tâches. Ces valeurs ne sont pas des maxima de campagne.
- miles.service et miles-companion.service actifs, sans changement des heures d’activation observées lors du banc, zéro relance automatique indiquée pour chacun. Aucun contrôle fonctionnel exhaustif de ces services. Aucune intervention sur le mécanisme A/B.

### Acquisition et relecture HTTP permanentes

| Relevé UTC | Succès connecteur | Échecs | Publications | Capteurs en ligne | Séquences bouton / distance / PIR |
|---|---:|---:|---:|---:|---|
| 16:48:17,435 | 291 | 0 | 522 | 3/3 | 13 778 / 555 583 / 13 819 |
| 16:48:47,494 | 316 | 0 | 567 | 3/3 | 13 793 / 556 197 / 13 834 |

25 acquisitions et 45 publications supplémentaires en 30,06 s. Origine réelle, contrat 1.1, aucune erreur consécutive ni erreur des sorties aux deux relevés. Pour chacun des trois capteurs, la dernière mesure valide correspondait à une ligne d’historique de même séquence, horodatage et valeur. Les totaux d’historique et la télémétrie concordaient à 567 mesures, dont 379 binaires et 188 distances.

Une borne temporelle fixe six secondes avant la première extraction a permis de relire deux fois les mêmes 513 lignes, identifiants uniques. Comparaison exacte de tous les champs malgré les insertions concurrentes. SHA-256 du tableau JSON à clés triées `2fc9b52979e5a1ced300801fa8b3c7d3f64f809418ce68ce75f45d5c3dc49c1f`. Cela établit la conservation pendant l’acquisition, sans essai de reprise de cette base après redémarrage.

La lecture directe de la carte et les deux diagnostics API concordaient. LED commandée éteinte. IR non armé, inactif, sans faute, zéro soumission et zéro fin locale, réception inconnue. Aucun geste demandé ni émission déclenchée.

### Contrôle local de SQLite sous authentification administrateur

Le compte SSH ne pouvait pas lire la configuration privée ni la base, comme attendu. L’opérateur a exécuté sur la console Debian le vérificateur préparé pour cette mission, SHA-256 `0276cbebfa0d2e81a530bf03588913c606ae3267819a59b0844df795307b62e4`. Ouverture de qualification.db avec mode=ro et query_only, dans une transaction de lecture. Seules les métadonnées du fichier de configuration ont été examinées.

```text
config 0o600 root
state 0o700 non-root
database 0o600 non-root
M048 SQL OK 606 rows 221184 bytes
```

Le contrôle local ultérieur porte sur 606 publications réelles de trois capteurs et 216 Kio logiques. integrity_check conforme, foreign_key_check vide, aucune clé dupliquée par démarrage, capteur, époque et séquence, table sensor_readings vide. Aucun changement de permission. Le nombre de lignes diffère des relevés HTTP précédents car le service continue d’acquérir.
