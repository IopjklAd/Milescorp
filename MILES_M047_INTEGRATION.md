# M047 · Intégration physique sur Windows

19 décembre 2026 · Codex · [Qualification](MILES_M047_QUALIFICATION_REPORT.md) · [Preuves](MILES_M047_EVIDENCE.md)

## Banc et provenance

ESP32 classique → Wi-Fi local → connecteur réel de l’API PC v0.2.0 → SQLite dédiée → GET de consultation. Le firmware expose le contrat de données 1.1. Le client contrôle l’identité configurée sur les trames de capteurs. Le diagnostic des sorties ne fournit pas cette identité et possède son propre horodatage.

- [Source de l’API M046.1](https://github.com/IopjklAd/Milescorp/commit/8fe0653b96df385b046f419bd0577076cbd74ea4) exportée depuis Git dans un dossier de travail sans fichier privé. Windows, Python 3.14.7, SQLite 3.50.4, Uvicorn, un processus sur la boucle locale.
- [Firmware M092-Q](https://github.com/IopjklAd/Milescorp/commit/c12343946317b065c42ccec8c408662878ed7911) et [rapport M092](https://github.com/IopjklAd/Milescorp/commit/a337d7957710015274ab19776ccd5606265fdfe1). Le second commit est documentaire. Identité attendue retrouvée à la dernière adresse connue, version 0.1.0-dev.2, GPIO26, XSHUT 25 et test volume actif. Profil compatible avec Q. Le SHA du binaire en flash ne se déduit pas de HTTP.
- Bouton P26, PIR P27, VL53L3CX sur SDA P22, SCL P21 et XSHUT P25. L’opérateur signale l’IR raccordé et la LED défectueuse débranchée. Aucune conclusion électrique sur l’alimentation. Le profil Q peut envoyer Volume + à chaque appui. Éloigner l’émetteur des appareils pour un nouvel essai de bouton.

## Reproduire sans utiliser la base personnelle

1. Exporter uniquement les sources suivies de l’API dans un dossier neuf, avec ses dépendances. Exclure les données, fichiers privés et environnements de travail. Réserver un chemin absolu neuf pour SQLite et vérifier sa résolution avant démarrage. Utiliser une base distincte pour les tests logiciels.
2. Renseigner localement les variables ci-dessous. Lancer Uvicorn avec `app.main:app` depuis la copie de MILES_API, sur la boucle locale, port 18471. N’utiliser ni rechargement ni processus concurrents d’acquisition. Contrôler le chemin effectif de la base et le connecteur actif.
3. Vérifier le contrat et l’identité à la source. Lire les routes PC ci-dessous, vérifier les identifiants de mesure et les champs dans SQLite en lecture seule. La date d’acquisition est une estimation. Une comparaison directe exige le même démarrage, capteur, séquence et instant d’échantillonnage.
4. Pour la péremption, espacer les acquisitions de 7 s et consulter la dernière valeur toutes les 310 ms. Pour les gestes, passer à un intervalle de 0,4 s. Tester séparément l’interruption ciblée, la reprise, le redémarrage de l’API sur le même fichier et le RESET physique autorisé. Attendre la sortie de préchauffage du PIR.
5. Pour l’endurance, intervalle configuré de 1 s après chaque cycle. Interroger les cinq routes rapides toutes les 3 s et compléter avec les neuf autres et une lecture directe toutes les 6 s environ. Mesurer au moins 1 800 s monotones. Après la capture, comparer toutes les pages avant une borne de fin fixe et les statistiques sur un nombre de lignes stable. Arrêter le serveur et vérifier SQLite.

| Variable | Valeur ou provenance |
|---|---|
| MILES_DATABASE_PATH | Chemin absolu de qualification isolé |
| MILES_ESP32_SENSORS_ENABLED | true |
| MILES_ESP32_DEVICE_ID | Identité locale attendue, privée |
| ESP32_HOST, ESP32_PORT | Adresse privée vérifiée et port 80 |
| MILES_SENSOR_INTERVAL | 7 puis 0.4 puis 1 selon la phase |
| MILES_SENSOR_TIMEOUT, MILES_SENSOR_BACKOFF_MAX | 2 s et 8 s |
| MILES_API_HOST, MILES_API_PORT | Boucle locale et 18471 |

## Surfaces contrôlées

Le connecteur lit `/api/sensors` et, après une trame 1.1 acceptée, `/api/actuators`. La sonde indépendante lit aussi `/api/sensors` avec le décodeur M046.1. Ce contrôle compare les données, avec une dépendance commune au décodeur. Aucune écriture réseau vers la carte.

Sous `/api/v1/sensors`, les cinq lectures rapides sont `/connector/status`, `/connector/actuators` et `/{id}/last` pour les trois identifiants. Le complément comprend la racine, `/availability`, `/telemetry`, les trois fiches `/{id}` et les trois `/{id}/history?limit=3`. Les identifiants sont `distance_01`, `button_01`, `motion_01`. Pour le contrôle complet, ajouter `end` et paginer par 500 avec `offset`.

Les diagnostics IR et LED ne sont pas des mesures. Une commande terminée localement ne garantit aucune réception. La route de dernière valeur est un instantané. Des appuis brefs entre deux acquisitions peuvent disparaître de l’historique. Pour exiger l’exhaustivité des événements, prévoir une qualification dédiée avec compteur de référence et gestes chronométrés.

```sql
PRAGMA integrity_check;
PRAGMA foreign_key_check;
SELECT data_origin, validity, sensor_id, COUNT(*)
FROM esp_publication GROUP BY 1,2,3;
SELECT boot, sensor_id, epoch, sequence, COUNT(*)
FROM esp_publication GROUP BY 1,2,3,4 HAVING COUNT(*) > 1;
SELECT COUNT(*) FROM sensor_readings;
```

Ne publier ni base, ni journaux bruts, ni identité réseau. Les chiffres de M047 décrivent le banc Windows. M093 et le déploiement Debian restent distincts.
