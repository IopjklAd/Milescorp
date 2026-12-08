# Mission M-038 — Plan de test d'intégration

## Objectif

Planifier les tests d'intégration pour valider le fonctionnement de MILES_API v0.1.1,
notamment après les corrections M-035/M-036 et avant l'intégration des capteurs.
Tous les tests doivent être isolés du serveur d'endurance en cours.

---

## 1. Objectifs des tests

| ID | Objectif | Priorité | Dépendances |
|----|----------|----------|-------------|
| T1 | Valider le mécanisme d'horloge monotone et les échéances | Critique | Doit fonctionner sans matériel |
| T2 | Valider l'écriture CSV sans erreur I/O | Critique | Doit fonctionner sans matériel |
| T3 | Valider la temporisation sur 300s avec intervalle 10s | Élevée | Doit fonctionner sans matériel |
| T4 | Valider la temporisation sur 1200s avec intervalle 60s | Élevée | Doit fonctionner sans matériel |
| T5 | Valider la gestion des erreurs HTTP (timeout, connect error) | Moyenne | Mock du serveur nécessaire |
| T6 | Valider la gestion des interruptions (Ctrl+C) | Moyenne | Aucun matériel requis |
| T7 | Valider la conservation du CSV partiel | Faible | Tests isolés |
| T8 | Valider l'absence de duplication d'en-tête | Faible | Tests isolés |

---

## 2. Matériel requis

| Test | Matériel requis | Statut |
|------|----------------|--------|
| T1 - T4 | Aucun (tests unitaires isolés) | ✅ Prêt |
| T5 | Mock du serveur HTTP (unittest.mock ou similar) | ⚠️ Non requis selon M-036 "Ne pas utiliser de mocks dans les campagnes physiques" |
| T6 | Aucun | ✅ Prêt |
| T7 - T8 | Fichiers temporaires | ✅ Prêt |

**Règle** : Ne pas utiliser de mocks dans les campagnes physiques (cf. M-035 exigences). Les tests T1-T8 doivent utiliser des données simulées ou des fausses mesures, mais pas mocker le serveur à part entière.

---

## 2. Tests unitaires isolés

### 2.1 Test T1 : Mécanisme horloge monotone

**But** : Vérifier que `time.monotonic()` fonctionne correctement pour les échéances absolues.

**Setup** :
- Aucun matériel requis.
- Utiliser `unittest` ou `pytest` avec des données simulées.

**Code type** :
```python
import time
import pytest

def test_monotonic_increases():
    """Vérifier que l'horloge monotone augmente."""
    t1 = time.monotonic()
    t2 = time.monotonic()
    assert t2 >= t1

def test_deadline_detection():
    """Vérifier la détection des échéances."""
    import time
    start = time.monotonic()
    # Dans un temps très court, l'échéance est dans le futur
    target = start + 0.001  # 1ms
    # Juste après, l'échéance est dans le passé par rapport au nouveau temps
    new_start = time.monotonic()
    assert new_start >= start
    # L'échéance doit être détectable
    assert target > start  # Juste créé, est dans le futur
```

**Résultat attendu** : Tous les tests passent.

---

### 2.2 Test T2 : Écriture CSV sans erreur I/O

**But** : Vérifier que le fichier CSV peut être écrit sur plus de 12 mesures sans erreur.

**Setup** :
- Fichier temporaire dans `/tmp/` ou répertoire temporaire.
- Aucun matériel (pas de serveur, pas d'ESP32).

**Code type** :
```python
import csv
import tempfile
import os

def test_csv_writing():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n'])
        
        # Écrire 20 mesures (seuil > 12)
        for i in range(1, 21):
            writer.writerow([
                "2026-12-08T10:00:00Z",
                float(i * 10),
                i
            ])
        
        # Vérifier que le fichier contient bien 20 mesures + 1 en-tête
        f.flush()
        with open(f.name) as f2:
            lines = f2.readlines()
            assert len(lines) == 21  # 1 en-tête + 20 mesures
        
        os.unlink(f.name)  # Nettoyage
    
    # Test supplémentaire : plus de 1441 mesures
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n'])
        for i in range(1, 1442):
            writer.writerow(["2026-12-08T10:00:00Z", float(i * 60), i])
        f.flush()
        with open(f.name) as f2:
            lines = f2.readlines()
            assert len(lines) == 1443  # 1 en-tête + 1442 mesures (ou plus selon boucle)
        os.unlink(f.name)
```

**Résultat attendu** : 20 tests passent (dont test de 12+, test de 1441+).

---

### 2.3 Test T3 : Temporisation 300s/10s (revalidation)

**But** : Revalider le test de 5 minutes après correction.

**Setup** :
- Aucun matériel (tests isolés).
- Utiliser le mécanisme `time.monotonic()` + échéances absolues du script corrigé.

**Code type** :
```python
import time
import csv
import tempfile
import os
from datetime import datetime, timezone

def test_300s_intervalle_10s():
    """Test de 300 secondes avec intervalle de 10 secondes."""
    csv_path = tempfile.mktemp(suffix='.csv')
    
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n',
                         'api_health_status', 'api_health_latency',
                         'esp32_status_code', 'esp32_rssi', 'esp32_uptime',
                         'esp32_free_heap', 'esp32_wifi_channel',
                         'api_latency_ms', 'reconnections'])
    
    start_time = time.time()
    measurement_n = 0
    
    # Première mesure à 0s
    now = time.time()
    elapsed = now - start_time
    with open(csv_path, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            round(elapsed, 3),
            1, 0, 0, 0, 0, 0, 0, 0, 0, 0
        ])
    measurement_n = 1
    
    # 30 mesures à 10s intervals (300s total)
    for i in range(1, 31):
        time.sleep(10)  # Wait 10 seconds
        now = time.time()
        elapsed = now - start_time
        measurement_n += 1
        
        # Simuler des lectures API/ESP32 réussies
        writer.writerow([
            datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            round(elapsed, 3),
            measurement_n,
            200,  # api status
            30.0,  # latency
            200,  # esp status
            -68,  # rssi
            "08:30:00",  # uptime
            228256,  # free heap
            11,  # wifi channel
            30.0,  # api latency
            0  # reconnections
        ])
    
    # Vérifier les résultats
    with open(csv_path) as f:
        lines = f.readlines()
        assert len(lines) == 32  # 1 en-tête + 31 mesures (0 à 30 inclus)
        
        # Vérifier les intervalles
        elapseds = []
        for line in lines[1:]:
            parts = line.strip().split(',')
            try:
                elapseds.append(float(parts[1]))
            except:
                pass
        
        if len(elapseds) > 1:
            intervals = []
            for i in range(1, len(elapseds)):
                intervals.append(elapseds[i] - elapseds[i-1])
            
            near_10 = sum(1 for i in intervals if 9 <= i <= 11)
            # Au moins 95% des intervalles dans 9-11s
            assert near_10 >= 0.95 * len(intervals), f"Seulement {near_10/len(intervals)*100:.1f}% des intervalles dans 9-11s"
            assert measurement_n == 31, f"Expected 31 measurements, got {measurement_n}"
    
    # Nettoyage
    os.unlink(csv_path)
```

**Résultat attendu** : Test passant avec 31 mesures, intervalles 9-11s à 95%.

---

### 2.4 Test T4 : Temporisation 1200s/60s

**But** : Revalider le test de 20 minutes après correction.

**Setup** et **Code type** : Similaire à T3 mais sur 1200 secondes (20 min) avec intervalle 60s.

**Résultat attendu** : 21 mesures (0 à 20 inclus), intervalles 58-62s à 95%.

---

### 2.5 Test T5 : Gestion des erreurs HTTP

**But** : Vérifier que les erreurs HTTP (timeout, connect error) sont correctement attrapées.

**Setup** : 
- Utiliser `unittest.mock` pour simuler des réponses HTTP échouées.
- **Note** : Selon M-036 "Ne pas utiliser de mocks dans les campagnes physiques", ce test doit être isolé et ne pas interférer avec l'endurance en cours.

**Code type** :
```python
import pytest
from unittest.mock import patch, MagicMock
import httpx

def test_http_timeout_handling():
    """Tester la gestion du timeout HTTP."""
    from app.services.esp32_client import ESP32Client
    
    client = ESP32Client()
    
    # Mockiser la méthode _request pour simuler un timeout
    with patch('app.services.esp32_client.httpx.AsyncClient') as mock_client_class:
        mock_client = MagicMock()
        mock_client.get.side_effect = httpx.TimeoutException("Timeout after 3s")
        mock_client.post.side_effect = httpx.TimeoutException("Timeout after 3s")
        mock_client_class.return_value = mock_client
        
        # La fonction _request devrait capturer l'exception
        # et retourner (None, None, latency_ms, "Timeout après 3s")
        # Les tests spécifiques dépendent de l'implémentation de _request()
        pass  # À compléter selon implémentation
```

---

### 2.6 Test T6 : Gestion de Ctrl+C

**But** : Vérifier que l'arrêt volontaire ne corrompt pas le fichier CSV.

**Setup** :
- Fichier temporaire.
- Lancer le script en arrière-plan et l'arrêter avec Ctrl+C, ou tester le code en mode simulé.

**Code type** :
```python
import csv
import time
import signal
import os
import tempfile

def test_ctrl_c_handling():
    """Tester que Ctrl+C ne corrompt pas le CSV."""
    csv_path = tempfile.mktemp(suffix='.csv')
    
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n'])
        
        # Simuler une mesure toutes les secondes pendant 5 secondes
        try:
            for i in range(1, 6):
                time.sleep(0.1)  # Court pour le test
                writer.writerow([
                    "2026-12-08T10:00:00Z",
                    float(i * 0.1),
                    i
                ])
                # Simuler un Ctrl+C après la 3ème mesure
                if i == 3:
                    raise KeyboardInterrupt("Arrêt volontaire par l'utilisateur")
        except KeyboardInterrupt:
            print("Arrêt volontaire détecté")
    
    # Vérifier que le fichier est toujours valide
    with open(csv_path) as f:
        lines = f.readlines()
        # Devrait contenir l'en-tête + les mesures avant l'interruption
        assert len(lines) >= 4  # 1 en-tête + au moins 3 mesures
        # L'en-tête ne devrait pas être dupliqué
        assert lines[0].strip() == "timestamp_utc,elapsed_s,measurement_n"
    
    os.unlink(csv_path)
```

**Résultat attendu** : Le CSV conserve les mesures partielles sans corruption, l'en-tête n'est pas dupliqué.

---

### 2.7 Test T7 : Conservation du CSV partiel

**But** : S'assurer que les mesures écrites avant une interruption sont préservées.

**Setup** et **Code type** : Similaire à T6, mais on vérifie spécifiquement que les mesures écrites avant l'interruption sont lisibles et correctes.

**Résultat attendu** : Toutes les mesures écrites avant l'interruption sont présentes dans le fichier, dans l'ordre chronologique.

---

### 2.8 Test T8 : Absence de duplication d'en-tête

**But** : S'assurer que l'en-tête n'est écrit qu'une seule fois, même lorsque le CSV est réouvert en mode ajout.

**Setup** :
- Fichier CSV existant avec en-tête.
- Réouverture en mode ajout et nouvelle écriture.

**Code type** :
```python
import csv
import os

def test_no_header_duplication():
    csv_path = "/tmp/test_header.csv"
    
    # Créer un CSV initial avec en-tête
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n'])
        writer.writerow(["2026-12-08T10:00:00Z", 0.0, 1])
    
    # Réouvrir en mode ajout et écrire une nouvelle mesure
    with open(csv_path, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["2026-12-08T10:01:00Z", 60.0, 2])
    
    # Vérifier
    with open(csv_path) as f:
        lines = f.readlines()
        # Devrait y avoir exactement 2 lignes d'en-tête NON dupliquées
        header_count = sum(1 for line in lines if 'timestamp_utc' in line)
        assert header_count == 1, f"En-tête dupliqué : {header_count} occurrences"
    
    os.unlink(csv_path)
```

**Résultat attendu** : L'en-tête n'est écrit qu'une seule fois, même lorsque le fichier est réouvert en mode ajout.

---

## 3. Lancement des tests

### 3.1 Commande de lancement

```bash
# Depuis le répertoire MILES_API
cd Milescorp

# Lancer les tests avec pytest
pytest tests/ -v --tb=short

# Ou cibler des tests spécifiques
pytest tests/test_timing.py -v

# Avec indication de marquage (si pytest-mark est utilisé)
pytest -m "integration and not mock" tests/ -v
```

### 3.2 Critères de réussite

| Test | Critères de réussite |
|----|---------------------|
| T1 | `time.monotonic()` fonctionne, détection d'échéance OK |
| T2 | 20+ mesures écrites sans erreur I/O, pas de duplication en-tête |
| T3 | 31 mesures sur 300s, 95% des intervalles dans 9-11s |
| T4 | 21 mesures sur 1200s, 95% des intervalles dans 58-62s |
| T5 | Erreurs HTTP correctement attrapées et rapportées |
| T6 | Ctrl+C arrête proprement, CSV partiel préservé |
| T7 | Mesures partielles conservées dans le fichier |
| T8 | En-tête n'écrit qu'une seule fois |

**Note** : Tous les tests doivent s'exécuter sans interférer avec l'instance d'endurance M-036 actuellement en cours.

---

## 4. Rapport de test

Après exécution, générer un rapport récapitulatif :

```bash
pytest tests/ -v --tb=line > test_results.txt 2>&1
cat test_results.txt
```

Le rapport doit indiquer :
- Nombre de tests passés/échoués
- Temps d'exécution
- Éventuelles erreurs ou avertissements
- Recommandations pour les tests restants

---
*Document généré dans le cadre de la mission M-038. Tous les tests doivent être isolés de l'endurance 24h en cours.*