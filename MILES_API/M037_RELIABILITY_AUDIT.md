# Mission M-037 — Audit de Fiabilité de MILES_API v0.1.1

## Objectif

Examiner la robustesse du système : timeouts, gestion d'erreurs, connexions,
États online/offline, concurrence, fuites mémoire, croissance des journaux.

---

## 1. Timeouts HTTP

### 1.1 Configuration Timeouts

**Fichier**: `app/config.py`, lignes 52
```python
ESP32_TIMEOUT_SECONDS: int = 3
```

**Fichier**: `app/services/esp32_client.py`, `_get_client()` méthode, ligne 47-50 :
```python
self._client = httpx.AsyncClient(
    timeout=httpx.Timeout(self.timeout),
    follow_redirects=True,
)
```
- **Timeout par requête**: 3 secondes (configuré)
- **Follow redirects**: Vrai
- **Évaluation**: Timeout raisonnable pour le matériel embarqué
- **Moyenne**: 3 secondes peuvent être courts si le WiFi a des congestions, mais adaptés au cas d'usage

### 1.2 Gestion des Timeout dans `_request()`

**Fichier**: `app/services/esp32_client.py`, lignes 96-98 :
```python
except httpx.TimeoutException as exc:
    latency_ms = (time.monotonic() - start) * 1000.0
    return None, None, latency_ms, f"Timeout après {self.timeout}s"
```
- **Évaluation**: Timeout correctement attrapé et rapporté
- **Latence mesurée**: Toujours mesurée même en cas d'échec (bonne pratique)
- **État**: **Correcte**

### 1.2.2 Timeouts dans les méthodes spécifiques

| Méthode | Timeout Effectif | Gestion |
|---------|-----------------|---------|
| `health()` | 3s | Retourne `online: False` avec `last_error` |
| `status()` | 3s | Retourne dictionnaire avec `online: False` |
| `ping()` | 3s | Retourne `online: False`, `latency_ms` quand même |
| `echo()` | 3s | Même schéma |
| `telemetry()` | 3s | Même schéma |

**Évaluation**: Cohérente à travers toutes les méthodes.

---

## 2. Gestion des Connexions

### 2.1 Client HTTP Réutilisé

**Fichier**: `app/services/esp32_client.py`, classe `ESP32Client` :
- `_client: httpx.AsyncClient | None = None` (attribut de classe)
- `_get_client()` crée le client une seule fois (pattern singleton)
- `close()` ferme proprement le client

**Évaluation** :
- **Avantage**: Surcoût évité de créer de nouveaux clients HTTP à chaque requête
- **Risque**: Si `close()` n'est jamais appelé, la connexion reste ouverte
- **Démontré**: Dans `app/main.py`, `lifespan` appelle `await esp32_client.close()` à l'arrêt (ligne 55)

### 2.2 Instance Globale

**Fichier**: `app/services/esp32_client.py`, ligne 215 :
```python
esp32_client = ESP32Client()
```
- **Évaluation**: Pattern singleton global
- **Risque**: Si plusieurs parties de l'application l'importent, elles réutilisent la même instance (intentionnel)
- **État**: **Correct** — intentionné comme singleton global

---

## 3. Exceptions

### 3.1 Types d'Exceptions Attrapées

**Fichier**: `app/services/esp32_client.py`, `_request()` méthode, lignes 96-107 :
```python
except httpx.TimeoutException as exc:
except httpx.ConnectError as exc:
except httpx.HTTPError as exc:
except Exception as exc:  # noqa: BLE001
```
- **TimeoutException**: Requête dépassant la limite de 3s
- **ConnectError**: Connexion refusée ou impossible
- **HTTPError**: Autres erreurs HTTP
- **Exception générique**: Filet de sécurité

**Évaluation**: Couverture exhaustive des exceptions prévues par la bibliothèque httpx.

### 3.2Propagation des Exceptions

**Observation** : Toutes les exceptions sont attrapées à l'intérieur de `_request()` et retournées sous forme de tuple `(status_code, data, latency_ms, error_message)`.
- **Aucune exception** ne dépasse vers les routes FastAPI.
- **Évaluation**: **Excellente** — aucune exception non attrapée ne pourra faire planter l'API.

---

## 4. Reconnexions

### 4.1 Logique de Reconnexion dans le Moniteur

**Fichier**: `app/services/device_monitor.py`, `_monitor_loop()` méthode, lignes 83-90 :
```python
async def _monitor_loop(self) -> None:
    while self._running:
        try:
            await self._poll()
        except Exception as exc:
            logger.exception("Erreur lors du sondage ESP32: %s", exc)
            self._record_failure(str(exc))

        await asyncio.sleep(self.poll_interval)
```
- **Intervalle de sondage**: `settings.ESP32_POLL_INTERVAL_SECONDS` = 5s (config.py ligne 53)
- **Comportement**: Si une sonde échoue, `_record_failure()` est appelé, puis la boucle attend 5s avant de réessayer.
- **Évaluation**: **Temporisation correcte** — pas de rafale de requêtes en cas d'échec.

### 4.2 Transition d'État

**Fichier**: `app/services/device_monitor.py`, `_record_success()` et `_record_failure()` :
- `_record_success()` : Reset `consecutive_failures = 0`, incrémente `offline_to_online_count`
- `_record_failure()` : Incrémente `consecutive_failures`, siwas_available → incrémente `online_to_offline_count`

**Évaluation** : Comptage de transitions bien défini. Pas de reconnexion automatique — le moniteur suit seulement l'état.

---

## 5. États Online/Offline

### 5.1 État Actuel (`is_available`)

**Fichier**: `app/services/device_monitor.py`, attribut ligne 37 :
```python
self.is_available: bool = False
```
Mis à jour dans `_record_success()` / `_record_failure()` (lignes 109-144).

**Évaluation** :
- Est `True` seulement après une requête réussie
- Devient `False` immédiatement après tout échec
- **Aucun délai** — l'état change instantanément

**Évaluation**: **Correct** — l'état reflète le résultat de la dernière sonde.

### 5.2 Dernière Erreur (`last_error`)

**Fichier**: `app/services/device_monitor.py`, ligne 40 et ligne 139 :
```python
self.last_error: str | None = None
```
Mis à jour dans `_record_failure()` avec le message d'erreur.

**Évaluation** : Toujours défini lorsque `is_available = False`. Lorsqu'`is_available = True`, est nettoyé à `None` (ligne 112).

**Évaluation**: **Cohérente** — l'erreur est claire à tout moment.

---

## 6. Cohérence de `last_error`

**Vérification** : Le champ `last_error` est :
- Mis à jour dans `_record_failure()` seulement (ligne 139)
- Nettoyé à `None` dans `_record_success()` (ligne 112)
- Lu dans les routes `health.py` ligne 38 et `system.py` ligne 48

**Exemple de flux** :
1. Démarrage : `is_available=False`, `last_error=None`
2. Sonde réussie : `is_available=True`, `last_error=None`
3. Sonde échouée (timeout) : `is_available=False`, `last_error="Timeout après 3s"`
4. Seconde sonche réussie : `is_available=True`, `last_error=None` (réinitialisé)

**Évaluation** : **Fiable** — l'état est toujours cohérent.

---

## 7. Cache Éventuel

**Observation** : Aucun mécanisme de cache dans :
- `app/services/esp32_client.py` — chaque requête effectue `await client.get/post(url)`
- `app/services/device_monitor.py` — chaque itération de `_poll()` effectue une nouvelle requête
- `app/routes/*` — pas de mise en cache des réponses

**Évaluation** : **Aucun cache** — toutes les requêtes vont vers le matériel réel à chaque appel.
- **Avantage**: Toujours des données à jour
- **Désavantage**: Surcoût réseau inéluctable (non évitable sans implémenter un cache)

---

## 8. Données Périmées

**Contexte** : Dans le test d'endurance M-036, les mesures étaient prises toutes les 60s avec `time.monotonic()` + échéances absolues.

**Évaluation** :
- Les données ESP32 (rssi, uptime, free_heap) sont prélevées à chaque sonde (toutes les 5s par le moniteur)
- Les routes API sont appelées directement, pas de mise en cache
- **Risque de données périmées**: Minimal — les données sont toujours fraîches à la réception
- **Condition** : Dans des réseaux très congestionnés, le délai entre la sonde et le traitement pourrait signifier que les données ont légèrement changé entre le moment de la sonde et son affichage, mais l'écart serait minime (< 1s)

**Conclusion** : Pas de préoccupation de données périmées dans l'architecture actuelle.

---

## 9. Conditions de Concurrence

### 9.1 Accès SQLite

**Fichier**: `app/services/database.py` :
- `_conn: sqlite3.Connection | None` — attribut de classe unique
- `_get_connection()` créé la connexion au besoin
- Toutes les opérations d'écriture (`insert`) utilisent le même curseur/connexion

**Mécanisme** : SQLite en mode single-thread par défaut.
- **Aucun verrouillage explicite** (`BEGIN EXCLUSIVE`, etc.)
- **Observation** : `sqlite3` en Python par défaut n'est pas thread-safe pour les connexions partagées

**Risque** : Si plusieurs tâches async écrivent simultanément via la même connexion, SQLite peut lever `sqlite3.OperationalError: database is locked`.

**Mesure d'atténuation** dans `database.py`, méthodes `log_event()`, `log_esp32_state_change()`, `log_communication_error()` :
```python
try:
    # exécution INSERT
    conn.commit()
except Exception:
    # Ne jamais faire planter l'API
    pass
```
- **Évaluation** : Les erreurs sont atténuées (silencieusement), ce qui masquerait les conflits d'accès.

**Gravité** : **Moyenne** — dans des conditions de haute concurrence (plusieurs sondes ESP32 en même temps + écritures database), il y a un risque de "database is locked". Le code actuel masque l'erreur plutôt que de la résoudre correctement.

### 9.2 Tâches Async simultanées

**Fichier**: `app/main.py`, `lifespan` :
```python
await esp32_monitor.start()
```
- `esp32_monitor` est une tâche async qui s'exécute en parallèle des requêtes FastAPI.
- Le moniteur s'exécute toutes les 5s (intervalle de sondage).
- Les requêtes API peuvent arriver à tout moment.

**Observation** : Pas de `lock` explicite entre le moniteur et les requêtes API. Les deux accèdent :
- `esp32_monitor.is_available` (lecture seule pour les routes)
- `esp32_monitor.last_error` (lecture)
- `database.py` écritures (via `log_event`, `log_esp32_state_change`)

**Évaluation** : **Risque de race condition** sur les écritures database, mais masqué par la gestion d'erreurs silencieuse.

---

## 10. États de Blocage (Deadlocks)

**Recherche** : Aucun motif de verrouillage circulaire détecté :
- Aucune acquisition de lock explicite dans le code
- SQLite n'utilise pas de locks personalisés (mode par défaut)
- `asyncio.sleep()` dans le moniteur ne bloque pas les autres tâches

**Évaluation** : **Aucun risque de deadlock** démontré.

---

## 11. Fuites Mémoire

### 11.1 Client HTTP `httpx.AsyncClient`

**Fichier**: `app/services/esp32_client.py` :
- Client créé une fois via `_get_client()`
- `close()` appelé dans `lifespan` (ligne 55 de main.py)
- **Pattern** : Reutilisation de connexion

**Risque** : Si l'application s'arrête brutalement (Ctrl+C) sans passer par l'arrêt graceful, `close()` n'est jamais appelé et la connexion TCP reste ouverte.

**Atténuation** :
- `asyncio` gère proprement les tâches cancelées
- Dans des conditions normales (arrêt SIGTERM), le lifespan s'exécute

**Évaluation** : **Risque faible** dans des conditions normales, modéré en cas d'arrêt brutal.

### 11.2 Croissance des Journaux

**Fichier** : Journalisation dans `system_events` table (DB SQLite) et fichiers `.log`.

**Observation** durant le test d'endurance M-036 :
- Les événements sont journalisés mais à un rythme modéré (événements de démarrage/arrêt, changements d'état ESP32)
- Aucune explosion de journal observée sur 12 mesures (l'endurance 24h n'a pas terminé à cause de l'erreur I/O)

**Gravité** : **Faible à Moyenne** — dépend de la fréquence des événements. Sur 24h avec sonde toutes les 5s, il pourrait y avoir ~ 8 640 entrées en DB + fichiers de log.

---

## 12. Gestion des Arrêts

### 12.1 Arrêt Graceful (Lifespan)

**Fichier**: `app/main.py`, fonction `lifespan()` :
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Démarrage ---
    await esp32_monitor.start()
    yield
    # --- Arrêt ---
    await esp32_monitor.stop()
    await esp32_client.close()
    db.close()
```
- **Ordre** : Arrêt moniteur → fermer client HTTP → fermer DB
- **Comportement** : Toutes les tâches async sont cancelées proprement

**Évaluation** : **Correcte** — ordre raisonnable.

### 12.2 Arrêt Brutal (Ctrl+C, SIGKILL)

**Observation** : Si le processus est tué de force :
- `lifespan` ne s'exécute pas
- `esp32_client.close()` n'est jamais appelé
- Connexions HTTP laissées ouvertes
- Tâche `esp32_monitor._task.cancel()` dans `stop()` peut lever `CancelledError` (attrapé via try/except)

**Évaluation** : **Risque modéré** de ressources non libérées en cas d'arrêt brutal.

---

## 13. Risques de Blocage (Blockings)

**Recherche** :
- Aucune fonction `time.sleep()` dans le code asynchrone (utilise `await asyncio.sleep()`)
- Aucune opération bloquante SQL sans attente
- Toutes les opérations HTTP sont asynchrones via `httpx.AsyncClient`

**Évaluation** : **Aucun risque de blocage synchronous** détecté.

---

## 12. Synthèse Fiabilité

| Catégorie | Gravité | Statut |
|-----------|---------|--------|
| Timeouts HTTP | Faible | Configuré à 3s, géré correctement |
| Gestion connexions | Faible | Client réutilisé, close() en lifespan |
| Exceptions | Aucune | Toutes attrapées dans `_request()` |
| Reconnexions | Faible | Surveillance toutes les 5s, pas de rafale |
| États online/offline | Faible | État cohérent, last_error géré |
| Concurrency SQLite | Moyenne | Risque "database is locked", erreurs masquées |
| Blocages | Aucune | Pas de locks synchrones, async uniquement |
| Fuites mémoire | Faible | Client httpx fermé en arrêt graceful |
| Données périmées | Faible | Aucune mise en cache, données toujours fraîches |
| Arrêt graceful | Faible | Lifespan correct, brutal risque modéré |

**Recommandations Prioritaires** :
1. **Haute** : Ajouter gestion correcte des erreures "database is locked" (retentatives ou file d'attente)
2. Moyenne : S'assurer que `.env` est créé avec les bonnes configurations avant production
3. Faible : Documenter le comportement en cas d'arrêt brutal

---

## 13. Risques Hypothétiques (Non-démontrés)

| Risque | Probabilité | Impact | Note |
|--------|-------------|--------|------|
| Base de données verrouillée sous charge élevée | Moyenne | Moyenne | Plusieurs sondes + écritures simultanées |
| Fuite progressive mémoire httpx | Très faible | Faible | Client réutilisé, pas de accumulation observée |
| État ESP32 incohérent entre routes | Faible | Faible | Toutes lectures via moniteur unique |
| Boucle infinie dans _monitor_loop | Très faible | Élevé | `self._running` contrôlé, cancel géré |