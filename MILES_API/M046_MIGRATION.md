# Migration SQLite v2 vers v3 · M046

Le chemin par défaut crée ou conserve la v2. Le connecteur actif demande la v3 par `initialize_schema(conn, connector=True)`. Une base déjà en v3 conserve cette version même après désactivation. Le script historique `migrate_0.2.0.py` conserve sa destination v2 sur une base v2. Une version supérieure à 3 est refusée.

## Préparation et retour arrière

1. Arrêter les écrivains. Prendre une sauvegarde cohérente avec l’API de sauvegarde SQLite, y compris les transactions validées du WAL. Vérifier la restauration dans un répertoire isolé. Ne jamais copier le seul fichier principal d’une base ouverte.
2. Sur cette **copie**, depuis `MILES_API`, dans l’environnement Python du projet, exécuter le fragment ci-dessous. Il exige un fichier existant et ne lance aucun client réseau. Donner à la copie le nom `m046-copy.db`.
3. Vérifier les résultats attendus 3, ok, liste vide, puis comparer les nombres de lignes des anciennes tables à la sauvegarde. Relancer sur la copie pour vérifier l’idempotence. Les tests de M046 créent eux-mêmes leurs bases jetables.
4. Si l’essai échoue, conserver la copie et le diagnostic localement. Pour revenir à un logiciel limité à v2, restaurer la sauvegarde v2 séparément, sans diminuer manuellement `user_version`. Les données v3 postérieures nécessitent une conservation à part. Aucune opération sur la base de production pendant M046.

```python
import sqlite3
from contextlib import closing
from app.services.schema import initialize_schema

with closing(sqlite3.connect("file:m046-copy.db?mode=rw", uri=True)) as conn:
    initialize_schema(conn, connector=True)
    print(conn.execute("PRAGMA user_version").fetchone()[0])
    print(conn.execute("PRAGMA integrity_check").fetchone()[0])
    print(conn.execute("PRAGMA foreign_key_check").fetchall())
```

## Invariants

La v2 impose une valeur à chaque ligne de `sensor_readings`, sans identité complète de publication. La v3 conserve les anciennes tables et leurs origines. Elle ajoute trois tables et leurs index dans une transaction `BEGIN IMMEDIATE`. Contrôles de colonnes, clés uniques, intégrité SQLite et références avant validation de version. Les écritures du connecteur utilisent WAL, synchronous FULL et une attente de verrou de 500 ms. Une trame produit une transaction indivisible pour les deux capteurs.

- `esp_boot` associe l’identité normalisée et le démarrage à une clé interne. Le dernier démarrage inséré pour la carte est courant. Un ancien démarrage connu est refusé. Une identité de démarrage inédite est acceptée. Une collision aléatoire sur le démarrage courant ou un rejeu inédit restent impossibles à distinguer dans tous les cas.
- `esp_publication` conserve séquence, époque, temps embarqués, réception et estimation UTC, état, unité, valeur nullable, statut natif, erreur et origine contrainte à `real`. Une publication est unique par démarrage, capteur, époque de séquence et séquence. Les refus annulent aussi les changements de curseur. Les données simulées v2 restent séparées.
- `esp_event` enregistre les transitions d’état et d’erreur. Une indisponibilité n’insère aucune mesure. Les ruptures et reprises du lien sur un même démarrage utilisent le marqueur `*`. Avant la première trame, les échecs restent dans les diagnostics mémoire. Un nouveau démarrage crée une nouvelle série. Le vieillissement purement local est calculé à la lecture.

La différence modulo 2³² doit être inférieure à la moitié du domaine. Une différence ambiguë ou rétrograde est rejetée. Un numéro qui diminue tout en avançant selon cette règle incrémente l’époque. Une séquence nouvelle requiert une progression de l’instant embarqué. Répéter une publication à l’identique n’ajoute aucune ligne. Son âge peut augmenter et sa valeur devenir masquée. L’uptime du démarrage peut avancer. Un saut n’est pas assimilé à une perte réseau.

Une absence supérieure à environ 24,86 jours rend l’ordre des millisecondes potentiellement ambigu. Les tours complets invisibles et les changements d’heure du PC ne se reconstituent pas à partir de ces seules données. Examiner les diagnostics et confirmer le démarrage réel avant une reprise après une telle absence. Prévoir une politique de rétention avant exploitation continue, sans purger les seules clés de déduplication.
