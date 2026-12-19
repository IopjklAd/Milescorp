# M046.1 · Preuves expurgées et reproduction

Référence API 6b5ebd3ca43b57d24ed710e430ac8078f185c3b1. Firmware de référence [M092-Q](https://github.com/IopjklAd/Milescorp/commit/c12343946317b065c42ccec8c408662878ed7911), branche firmware à a337d7957710015274ab19776ccd5606265fdfe1. Comparaison avec le code de sérialisation des capteurs et des sorties et avec les trames du test d’intégration natif. Aucune lecture matérielle.

## Exécutions du 18 décembre 2026

Windows, Python 3.14.7, pytest 8.4.2, HTTPX 0.28.1. Les résultats proviennent de copies sélectives distinctes. Le 19 décembre, les 52 fichiers Python de la copie candidate et le jeu de rejeu étaient identiques aux fichiers du dépôt de travail.

| Exécution | Résultat | Durée du lanceur |
|---|---:|---:|
| M043 avant intervention | 325/325 | 22,684 s |
| M046 avant intervention | 103/103 | 6,66 s |
| M043 sur candidat | 325/325 | 21,521 s |
| M046 sur candidat | 103/103 | 7,03 s |
| M046.1 sur candidat | 47/47 | 2,03 s |

Les 43 premiers tests de développement et les rejeux intermédiaires ne sont pas cumulés. Les 325 contrôles historiques couvrent simulateur 45, écriture 30, API 34, robustesse 20, pytest 52, communication 24, intégrité 22, temps 22, étendus 46 et endurance 30. Avertissements pytest observés sur le candidat, respectivement 93 pour le sous-ensemble historique, 183 pour M046 et 66 pour M046.1. Aucune nouvelle mesure de couverture revendiquée.

## Points de contrôle

- Le [jeu de rejeu](MILES_API/tests/m046_1_replay.json) contient 19 réponses de capteurs et la sortie actionneurs du programme natif de test du sketch. Identité et démarrage retirés puis remplacés par des valeurs synthétiques pendant le test. La télémétrie générale ne fait pas partie de cette importation.
- Rejeu avec réouverture de la base après 15 trames. 16 publications distinctes, aucun ajout au second passage immédiat de chaque trame. Derniers changements du PIR persistés dans l’ordre null, 60080, 60080, 62111 ms. Intégrité SQLite vérifiée.
- Endurance virtuelle complémentaire, 1 000 trames originales plus 1 000 répétitions, quatre démarrages, 3 000 publications et 1 000 lignes PIR, aucune violation de clé étrangère. Ce test n’équivaut pas à une endurance matérielle.
- Requêtes GET vers un serveur local éphémère, vérification de l’ordre des deux routes et de l’absence de propagation de cookie. Routes PC exercées par transport ASGI. Aucun accès au réseau ESP32. Refus des écritures sur la route de diagnostic.
- Mauvais profil, inventaire incohérent, horodatage futur, retour des compteurs, conflit de publication, panne SQLite, ancien démarrage, HTTP 404, double Content-Type, expiration et perte de communication éprouvés avec des données synthétiques. Le diagnostic ne peut pas transformer une fin locale en réception.

## Reproduction

Dans une copie propre, conserver MILES_API/app, scripts, tests, les dépendances, le script de migration et tests/test_sensor_models.py à la racine du dépôt. Exclure les configurations privées et les bases réelles. Préparer les dépendances de développement puis exécuter dans MILES_API avec une base jetable neuve. Ces commandes utilisent PowerShell.

```powershell
$env:ESP32_HOST = '127.0.0.1'
$env:ESP32_PORT = '1'
$env:MILES_ESP32_SENSORS_ENABLED = 'false'
$env:MILES_DATABASE_PATH = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString() + '.db')
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
python -B tests/qualification/run_qualification.py
python -B -m pytest -p pytest_asyncio.plugin --asyncio-mode=auto -p no:cacheprovider -q --disable-warnings tests/test_m046.py
python -B -m pytest -p pytest_asyncio.plugin --asyncio-mode=auto -p no:cacheprovider -q --disable-warnings tests/test_m046_1.py
```
