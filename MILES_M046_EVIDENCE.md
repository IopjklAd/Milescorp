# M046 · Preuves expurgées de qualification

13 décembre 2026 · [Rapport](MILES_M046_QUALIFICATION_REPORT.md) · [Banc](MILES_API/tests/test_m046.py) · [Lanceur historique](MILES_API/tests/qualification/run_qualification.py)

## Provenance du code testé

- API au départ, locale et distante, `3eb111d183cec766422e6ad6c5308aaa400d6319`. Inscription de TASK-M046 dans `748b36eb45f91237b106786fdddf9ad2fb278711`.
- Firmware consulté en lecture seule, `ab4eabcc415463712a535b5a8d082f0da93ead01`.
- Arbre Git de l’index avant ajout des rapports et guides, `5b8e940b82a37f1fde568f9612c670808ea4b9be`. Sous-arbre `MILES_API/app` = `ac9c1aebfdba34699fad458cbbe82404d339e801`. Sous-arbre `MILES_API/tests` = `a0f752a7f394c0174456aacddd7bf44f3d3dfb8e`. Comparer avec `git rev-parse HEAD:MILES_API/app HEAD:MILES_API/tests`.
- Export Git sélectif du code, scripts, tests, dépendances, migration et test racine de modèles, hors fichiers non suivis, base locale et configuration privée. Tests exécutés sous Windows, Python 3.14.7, SQLite 3.50.4, FastAPI 0.149.0, Pydantic 2.14.4, HTTPX 0.28.1, pytest 8.4.2, pytest-asyncio 0.25.3 et coverage 7.18.0.

## Campagnes observées

Contrôle avant développement sur l’export de référence, 325/325 en 29,394 s. Comptes de la qualification instrumentée finale ci-dessous. Les deux exécutions historiques ne sont pas cumulées.

| M043 | Réussis | Attendus |
|---|---:|---:|
| simulator | 45 | 45 |
| write | 30 | 30 |
| api | 34 | 34 |
| robustness | 20 | 20 |
| pytest | 52 | 52 |
| communication | 24 | 24 |
| integrity | 22 | 22 |
| temporal | 22 | 22 |
| extended | 46 | 46 |
| endurance | 30 | 30 |
| **Total** | **325** | **325** |

```text
TOTAL: 325
PASS: 325
FAILED CAMPAIGNS: 0
DURATION: 37.157
```

Sortie finale du banc M046, distinct du sous-ensemble pytest historique.

```text
103 passed, 183 warnings in 10.82s
```

Les 52 tests pytest historiques ont émis 93 avertissements. Le banc complémentaire a notamment montré des dépréciations des politiques de boucle asyncio sous Python 3.14. Les avertissements ne sont pas comptés comme des validations.

| Périmètre combiné M043 et M046 | Lignes exécutables couvertes | Branches couvertes |
|---|---:|---:|
| Tout `app` | 1 345 / 1 390 (96,76 %) | 291 / 314 (92,68 %) |
| Modèle de trame | 76 / 76 | 16 / 16 |
| Fournisseur | 139 / 141 | 31 / 32 |
| Service de lecture | 27 / 27 | 4 / 4 |
| Persistance | 62 / 62 | 20 / 20 |
| **Quatre nouveaux modules** | **304 / 306 (99,35 %)** | **71 / 72 (98,61 %)** |

Dans le fournisseur, le second échec lors de la journalisation d’une panne et le chemin sans création de tâche dans `start` restent hors couverture. Le calcul global comprend les adaptations des modules historiques.

## Cas déterminants et résultats

- Rejets vérifiés sur le décodeur et le client de production, notamment type de contenu répété, redirection, HTML, troncature, corps trop grand, NaN, Infinity, clé répétée, version, inventaire, unités, statut natif et incohérences temporelles. Une trame au bouton invalide ne valide pas la distance seule.
- Serveur TCP local éphémère avec réponse HTTP fragmentée au format chunked. Autres pannes injectées via transport HTTPX, 44 échecs consécutifs, plafond configuré à 2 s, reprise et nouveau démarrage. Une requête suspendue atteint son échéance et un appel simultané est refusé. Une trame figée pendant 60 s virtuelles est périmée.
- Deux cycles de vie FastAPI sur la même base. La même trame produit deux insertions puis zéro à la reprise. La mesure simulée préexistante ne contamine pas les agrégats. Après indisponibilité de la distance, le bouton continue et le total historique valide atteint trois.
- Refus de la seconde création de table par l’autoriseur SQLite, retour en v2 sans table de démarrage. Nouvelle migration, réexécution, conservation de l’historique, rejet d’une identité sans contrainte unique. Annulation par déclencheur sur le deuxième capteur, zéro ligne dans les trois tables. Vingt écritures concurrentes d’une même trame sur cinq threads, deux publications au total. Verrou maintenu puis libéré, erreur de stockage puis reprise.
- Débordement simultané des millisecondes et de la séquence, recul UTC de deux heures, conflit de valeur, ordre inverse et démarrage retiré testés.

## Endurance virtuelle et performances

3 000 trames doubles, 300 répétitions, six démarrages, 30 interruptions de trois signalements chacune. **6 000 publications, zéro doublon, 60 transitions de liaison**, intégrité SQLite ok et aucune violation de clé étrangère. Horloge simulée par pas de deux secondes. Décodage et persistance réels, hors transport HTTP et sans carte.

| Mesure en µs par trame | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|
| Décodage et validation | 319,50 | 572,80 | 955,80 | 11 624,40 |
| Transaction SQLite | 1 469,40 | 2 258,40 | 5 734,60 | 55 876,80 |

Boucle complète en 7,668 s, 5,375 s CPU du processus et 782,47 publications/s. Les quantiles portent sur les 3 000 trames nouvelles. Le débit inclut la génération, les répétitions, les interruptions et l’instrumentation.

| Trames | 0 | 500 | 1 000 | 1 500 | 2 000 | 2 500 | 3 000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base logique en octets | 98 304 | 282 624 | 475 136 | 663 552 | 856 064 | 1 040 384 | 1 245 184 |
| Allocations Python vivantes après collecte | — | 17 883 | 33 978 | 36 696 | 55 886 | 58 356 | 59 934 |

Pic tracemalloc de 90 316 octets sur la boucle. Mesure partielle des allocations Python, hors mémoire native SQLite et RSS total. Tailles par nombre de pages, hors WAL et SHM. La croissance observée reste sous les plafonds du test. Aucun engagement sur la rétention à long terme.

## Reproduction hors ligne

Depuis une copie sans configuration privée, dans `MILES_API`, avec les dépendances de développement installées, fixer `ESP32_HOST=127.0.0.1`, `ESP32_PORT=1`, `MILES_ESP32_SENSORS_ENABLED=false`, `MILES_DATABASE_PATH` vers un fichier jetable et `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. La variable facultative `M046_METRICS` désigne un fichier JSON de sortie neuf hors dépôt.

```text
python -B tests/qualification/run_qualification.py
python -B -m pytest -p pytest_asyncio.plugin --asyncio-mode=auto -p no:cacheprovider -q --disable-warnings tests/test_m046.py
```

Pour la mesure combinée, créer un dossier temporaire dédié sur PYTHONPATH avec un fichier sitecustomize.py important coverage puis appelant `coverage.process_startup()`. Faire pointer COVERAGE_PROCESS_START sur un fichier contenant la configuration suivante et COVERAGE_FILE sur le fichier .coverage dans ce dossier.

```ini
[run]
branch = True
source = app
parallel = True
```

Après les deux commandes, retirer l’instrumentation de démarrage et le dossier de PYTHONPATH. Garder COVERAGE_FILE, puis exécuter `python -m coverage combine DOSSIER_TEMPORAIRE` et `python -m coverage json`. La combinaison finale a agrégé onze fichiers et en a ignoré un. Les journaux bruts, chemins personnels, bases, fichiers d’environnement et artefacts de couverture restent hors publication.

## Contrôle de publication

Les ajouts des 19 fichiers de la mission ont été examinés par motifs, sans alerte sur les lignes ajoutées. Le contrôle des fichiers entiers signale deux correspondances potentielles de données personnelles dans STATUS.md. Comparaison avec la référence effectuée octet par octet, les deux correspondances sont antérieures et le contenu initial est intégralement préservé. Les 29 liens relatifs des ajouts ont été résolus dans l’index. Les empreintes de la base locale, de HANDOFF et de TASKS sont identiques à celles du début de mission. Aucun fichier de base, binaire ou configuration privée ajouté.
