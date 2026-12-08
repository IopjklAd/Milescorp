# Mission M-037 — Audit des Performances de MILES_API v0.1.1

## Objectif

Analyser les indicateurs de performance sans générer de charge supplémentaire.
Identifier les appels redondants, les coûts des opérations, et l'utilisation des ressources.
Ne pas exécuter de benchmarks actifs contre l'instance d'endurance.

---

## 1. Appels Réseau Redondants

### 1.1 Schéma d'Interrogation dans les Routes

**Route `/api/v1/health`** (`app/routes/health.py`) :
- Effectue 1 requête vers ESP32 via `esp32_monitor.is_available`
- Aucune requête HTTP directe vers l'API health dans cette route (l'état ESP32 est déjà sondé par le moniteur)

**Route `/api/v1/system/status`** (`app/routes/system.py`) :
- Vérifie l'accessibilité de la base de données (1 petite requête SQL `SELECT 1`)
- Utilise `esp32_monitor.is_available` (état en mémoire, pas nouvelle requête)
- **Total**: 1 requête SQL légère + état ESP32 en mémoire

**Route `/api/v1/esp32/status`** (`app/routes/esp32.py`) :
- Déclenche `await esp32_client.status()` 
- Cette méthode appelle `_request("GET", "/api/status")` → **1 requête HTTP vers ESP32**
- Retourne ~15 champs de données dans un seul payload

**Route `/api/v1/esp32/health`** (`app/routes/esp32.py`) :
- Déclenche `await esp32_client.health()`
- 1 requête HTTP vers ESP32 `/api/health`

**Route `/api/v1/esp32/ping`** (`app/routes/esp32.py`) :
- 1 requête HTTP vers ESP32 `/api/ping`
- Mesure de latence uniquement

**Route `/api/v1/esp32/telemetry`** (`app/routes/esp32.py`) :
- 1 requête HTTP vers ESP32 `/api/telemetry`

**Observation** : Chaque route ESP32 déclenche exactement **1 requête HTTP** vers le dispositif.
Aucune route ne fait de requêtes en double vers la même endpoint.

### 1.2 Requêtes API MILES Interne

L'API MILES elle-même (routes `/api/v1/health`, `/api/v1/system/status`) ne font **aucune requête HTTP vers elles-mêmes**.
L'état est suivi en mémoire via `esp32_monitor` objet global.

**Évaluation** : **Aucun appel redondant** détecté. Chaque endpoint a un but précis et ne répète pas d'interrogations.

---

## 2. Requêtes HTTP Séquentiel Inutiles

### 2.1 Chaîne d'Appels dans `esp32_client._request()`

**Fichier**: `app/services/esp32_client.py`, lignes 73-79 :
```python
if body is not None:
    resp = await client.post(url, json=body)
else:
    resp = await client.get(url)
```
- **1 requête HTTP** par appel de méthode
- Aucune requête en amont ou en aval
- **Évaluation**: **Optimisée** — 1 requête = 1 opération demandée

### 2.2 Moniteur ESP32 `_poll()`

**Fichier**: `app/services/device_monitor.py`, lignes 92-105 :
```python
async def _poll(self) -> None:
    self.last_attempt = time.monotonic()
    try:
        status = await self.client.status()  # 1 requête HTTP
        if status.get("online"):
            self._record_success(status)
        else:
            self._record_failure(status.get("last_error", "Erreur inconnue"))
    except Exception as exc:
        self._record_failure(str(exc))
```
- **Fréquence**: Toutes les `ESP32_POLL_INTERVAL_SECONDS` = 5s (config.py)
- **1 requête toutes les 5s** vers l'ESP32
- **Évaluation**: **Fréquence adaptée** au cas d'usage (surveillance tous les 5s est raisonnable)

---

## 3. Création Répétée des Clients HTTP

### 3.1 Pattern Singleton

**Fichier**: `app/services/esp32_client.py` :
```python
class ESP32Client:
    def __init__(self):
        self.host = host or settings.ESP32_HOST
        self.port = port or settings.ESP32_PORT
        self.timeout = timeout_seconds or settings.ESP32_TIMEOUT_SECONDS
        self.base_url = f"http://{self.host}:{self.port}"
        self._client: httpx.AsyncClient | None = None  # Initialisé à None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:  # Création unique
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
            )
        return self._client
```
- **Création**: Une seule fois au premier appel
- **Réutilisation**: Toutes les routes et le moniteur utilisent la même instance
- **Fermeture**: `await esp32_client.close()` dans `lifespan`

**Évaluation** :
- **Avantage**: Surcoût d'initialisation d'évité (création de socket, handshake TLS si HTTPS)
- **Désavantage**: Si le client reste ouvert pendant longtemps, les sockets inactifs peuvent nécessiter un `keep-alive` ou un rafraîchissement
- **État**: **Correcte** — pattern singleton bien implémenté

### 3.2 Instance Globale

**Fichier**: `app/services/esp32_client.py`, ligne 215 :
```python
esp32_client = ESP32Client()
```
- Une seule instance globale utilisée à travers tout l'application
- **Évaluation**: **Aucun surcoût** de multiples instances

---

## 3. Opérations Synthchrones dans des Fonctions Asynchrones

### 3.1 Recherche de `time.sleep()` vs `asyncio.sleep()`

**Recherche** dans tout le code MILES_API :
- `time.sleep()` trouvé dans :
  - `app/main.py` ligne 30 : `uptime = time.monotonic() - START_TIME` (non-bloquant, juste calcul)
  - `app/routes/health.py` ligne 30 : même schéma
  - `app/routes/system.py` ligne 30 : même schéma
  - `app/services/esp32_client.py` lignes 71, 81, 97, 100, 103, 106 : `time.monotonic()` (non-bloquant)
  - `app/services/database.py` ligne 39: etc.
  - Divers scripts de test (`scripts/test_endurance_physical.py`)
- **Aucun** `time.sleep()` (bloquant) trouvé dans les fonctions `async def` principales
- `asyncio.sleep()` trouvé dans `app/services/device_monitor.py` ligne 90

**Évaluation** : **Aucune opération sincrone bloquante** dans les fonctions asynchrones. Toutes les appels `time.monotonic()` sont des calculs instantanés (non-bloquants).

---

### 3.2 Requêtes SQL

**Fichier**: `app/services/database.py` :
- Toutes les requêtes utilisent `conn.cursor().execute(...)` 
- Aucune opération SQL lourde (pas de JOINs complexes, pas de sous-requêtes)
- Les requêtes sont :
  - `CREATE TABLE IF NOT EXISTS` (exécutée une seule fois au démarrage)
  - `INSERT INTO ... VALUES (?, ?, ?, ?)` (petite insertion, quelques champs)
  - `SELECT 1` (dans vérification système status route)
  - `datetime.now(timezone.utc).isoformat()` (formatage heure, non SQL)

**Coût** : SQLite sur localhost avec des opérations simples est très rapide (< 1ms par opération).

**Évaluation** : **Coût négligeable** — les opérations SQL n'étant pas le goulot d'étranglement.

---

## 4. Utilisation de la Mémoire

### 4.1 Structure des Données

**ESP32Monitor** (`app/services/device_monitor.py`, attributs ~25 champs) :
- Toutes les valeurs sont `int | None`, `float | None`, `str | None`, ou `bool`
- Aucune structure de données récursive ou grande taille
- **Taille estimée**: < 500 octets par instance

**ESP32Client** (`_client` unique) :
- Client httpx avec pool de connexions interne
- **Taille estimée**:Quelques Ko pour le pool

**Base de Données SQLite** (`data/miles.db`) :
- 3 tables avec quelques champs chacune
- **Taille** : Dépend de la quantité d'événements journalisés
- Sur endurance M-036 (12 mesures): Quelques dizaines de lignes

**Évaluation** : **Utilisation mémoire maîtrisée** — aucune structure géante, pas de croissance incontrôlée à court terme.

---

### 4.2 Croissance Attendue sur 24h

Si le test endurance s'exécute 24 heures :
- **Sondes ESP32 toutes les 5s**: 8,640 sonde×~15 champs = ~129,600 champs lus
- **Événements système**: Dépendre des démarrages/arrêts (probablement peu nombreux)
- **Entrées DB**: Estimé ~10-50 événements sur 24h (démarrage, changements d'état)
- **Taille DB**: Probablement < 1 MB même sur 24h

**Mise en garde** : Les CSV de test endurance contiennent ~1,440 mesures (24h × 1/minute... attend 60s intervalle = 1,440 mesures). Chaque mesure contient ~12 champs → ~17,000 champs de données CSV. Non stockés en mémoire mais sur disque.

---

## 5. Gestion des Ressources

### 5.1 Fermeture des Connexions

**Voie de fermeture documentée** (`app/main.py` lifespan, lignes 53-56) :
```python
await esp32_monitor.stop()
await esp32_client.close()
db.close()
```
- **Ordre** : Moniteur → Client HTTP → Base de données
- **Sécurité** : Toutes les méthodes `__aexit__` / `close()` sont appelées dans cet ordre

**Observation** : Le pattern est cohérent à travers les 3 composants.

### 5.2 Gestion des Signaux d'Arrêt

**Fichier**: `app/services/device_monitor.py`, méthode `stop()` :
```python
async def stop(self) -> None:
    self._running = False
    if self._task is not None:
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass
```
- **Cancel** : La tâche de surveillance est cancelée
- **Try/except** : `CancelledError` attrapé — pas de propagation
- **Évaluation**: **Correcte**

---

## 6. Risques de Fuite Mémoire

### 6.1 Non-démontrés

| Risque | Preuve |
|--------|--------|
| Accumulation de entrées DB | Non démontré — les inserts sont rares (événements, pas mesures) |
| Croissance des fichiers log | Non démontré — sur endurance partielle, croissance lineaire modérée |
| Surcroît client httpx | Non démontré — client singleton, fermé en arrêt |
| Tableaux de données qui grandissent | Non démontré — toutes les structures ont taille fixe |

### 6.2 Hypothèses

- Si le moniteur ESP32 tourne indéfiniment sans arrêt, `is_available`, `last_error`, et les champs de firmware se mettront à jour à chaque sonde (c'est l'intention).
- Les anciens états sont remplacés (pas de historique conservé en mémoire, seulement l'état courant).
- La DB s'agrandit linéairement avec le nombre d'événements journalisés.

---

## 7. Coûts des Tâches de Fond

### 6.1 Moniteur ESP32

**Consommation** :
- **CPU** : `asyncio.sleep(5)` libère le thread entre les sondes — utilisation CPU quasi nulle entre les sondes
- **RAM** : Voir section 4 (structure fixe ~500 octets)
- **Réseau** : 1 requête HTTP toutes les 5s vers ESP32 (~20 requêtes/minute, très faible bande passante)

**Évaluation** : **Coût extrêmement faible** — conçu pour fonctionner en tâche de fond continue sans impacter les performances de l'API.

### 6.2 Aucune autre tâche de fond

**Observation** : Aucune autre tâche async planifiée dans l'application en dehors du moniteur ESP32.
- Pas de planificateur cron interne
- Pas de minuteries périodiques supplémentaires
- Pas de compression de journaux en arrière-plan

**Évaluation** : **Aucune tâche de fond supplémentaire** — seule la surveillance ESP32 s'exécute.

---

## 7. Synthèse Performances

| Catégorie | Coût | Statut |
|-----------|------|--------|
| Appels réseau redondants | Aucun | Chaque endpoint effectue 1 requête ciblée |
| Requêtes séquentielles inutiles | Aucun | Chaîne d'appels optimisée |
| Création clients HTTP | Faible | Singleton, créé 1 seule fois |
| Opérations synchrones dans async | Aucun | Aucun `time.sleep()` bloquant |
| Opérations SQL | Négligible | Requêtes simples, SQLite locale |
| Utilisation mémoire | Faible | Structures fixes, pas de croissance |
| Croissance données | Faible | Ligneaire, contrôlée sur 24h |
| Gestion ressources | Correcte | Fermeture documentée dans lifespan |
| Tâches de fond | Très faible | 1 seule (moniteur ESP32, toutes les 5s) |

**Goulots d'étranglement potentiels** :
1. Sous charge très élevée (nombreuses requêtes simultanées), la base SQLite pourrait être verrouillée (voir audit fiabilité)
2. Arrêt brutal leaving des connexions HTTP ouvertes

**Recommandations** :
1. La performance actuelle est **adéquate** pour le cas d'usage (API locale, surveillance ESP32)
2. Aucun optimisation immédiate nécessaire sur les chemins chauds
3. Voir audit fiabilité pour le verrouillage SQLite

---

## 8. Références aux Mesures Réelles

Durant le test d'endurance M-036 (12 mesures sur ~20 minutes) :
- Temps de réponse santé API: 1-47 ms (D02 test)
- Temps de réponse ESP32 direct: 36-241 ms (D03 test)
- Temps de réponse via Uvicorn: 47-248 ms (D04 test)
- Intervalle de sondage moniteur: Toutes les 5s (configuré)
- Aucune surcharge notable détectée sur l'instance d'API locale

**Conclusion** : Les performances sont **consistent** et dans les attentes pour une API locale avec matériel embarqué.

---

## 9. Recommandations Non Immédiates

1. Laisser tel quel — les performances sont satisfaisantes
2. Si charge attendue augmente considérablement, considérer :
   - Mise en cache résumé état ESP32 (toutes les N minutes, pas à chaque requête)
   - Passer SQLite vers un serveur DB dédié sous forte charge
   - Augmenter `ESP32_POLL_INTERVAL_SECONDS` de 5s à 10s si la bande passante devient un souci