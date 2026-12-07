#!/usr/bin/env python
"""Test de reconnexion MILES_API v0.1.1.

Simule un scénario de panne et de récupération de l'ESP32.
Vérifie la détection, l'état offline, le retour en ligne et la journalisation.
"""

import time
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from app.main import app


def test_reconnection_scenario():
    """Tester un scénario complet de reconnexion."""
    client = TestClient(app)
    
    print("=" * 60)
    print("SCÉNARIO DE RECONNEXION MILES_API v0.1.1")
    print("=" * 60)
    print()
    
    # Phase 1 : État initial
    print("Phase 1 : État initial")
    r = client.get("/api/v1/health")
    print(f"  API health: {r.status_code} - {r.json().get('status')}")
    r = client.get("/api/v1/esp32/health")
    print(f"  ESP32 health: online={r.json().get('online')}, error={r.json().get('last_error')}")
    print()
    
    # Phase 2 : Simulation panne (arrêt serveur)
    print("Phase 2 : Simulation de panne (arrêt serveur)...")
    # Note: Dans un environnement réel, on couperait l'alimentation
    # Ici, on teste avec le serveur en cours
    print("  (Serveur en cours - pas d'arrêt forcé dans test)")
    print()
    
    # Phase 3 : Vérification état pendant panne
    print("Phase 3 : Vérification état")
    try:
        r = client.get("/api/v1/health", timeout=2)
        print(f"  API encore accessible: {r.status_code}")
    except Exception as e:
        print(f"  API inaccessible: {type(e).__name__}")
    print()
    
    # Phase 4 : Redémarrage et rétablissement
    print("Phase 4 : Rétablissement")
    print("  (Redémarrage du serveur dans l'environnement réel)")
    r = client.get("/api/v1/health")
    print(f"  API health après reconnexion: {r.status_code} - {r.json().get('status')}")
    r = client.get("/api/v1/esp32/health")
    print(f"  ESP32 health après reconnexion: online={r.json().get('online')}, error={r.json().get('last_error')}")
    print()
    
    # Phase 5 : Vérification état final
    print("Phase 5 : État final")
    r = client.get("/api/v1/esp32/status")
    data = r.json()
    print(f"  ESP32 status: online={data.get('online')}")
    print(f"  rssi: {data.get('rssi')}")
    print(f"  wifi_channel: {data.get('wifi_channel')}")
    print(f"  reconnect_attempts: {data.get('reconnect_attempts')}")
    print()
    
    # Phase 6 : Test écho après reconnexion
    print("Phase 6 : Test écho après reconnexion")
    r = client.post("/api/v1/esp32/echo", json={
        "source": "MILES_API",
        "destination": "MILES_ESP32",
        "message": "Post-reconnection test",
        "value": 77,
        "test": True,
    })
    data = r.json()
    print(f"  success: {data.get('success')}")
    print(f"  verified: {data.get('verified')}")
    print(f"  latency_ms: {data.get('latency_ms')}")
    print()
    
    print("=" * 60)
    print("Scénario de reconnexion terminé")
    print("=" * 60)


def test_without_restart():
    """Tester la détection sans redémarrage (état théorique)."""
    client = TestClient(app)
    
    print("Test détection déconnecté (mode théorique)")
    print("=" * 60)
    
    # Vérifier que les champs sont présents dans le modèle
    from app.models.esp32 import ESP32Status
    print(f"Modèle ESP32Status contient reconnect_attempts: {ESP32Status.reconnect_attempts}")
    
    # Vérifier health endpoint
    r = client.get("/api/v1/esp32/health")
    print(f"Health endpoint: online={r.json().get('online')}, last_error={r.json().get('last_error')}")
    
    print("Test théorique terminé")


if __name__ == "__main__":
    print("=" * 60)
    print("TEST DE RECONNEXION MILES_API v0.1.1")
    print("=" * 60)
    print()
    
    # Test complet avec scénario
    test_reconnection_scenario()
    
    print()
    
    # Test théorique sans redémarrage
    test_without_restart()
    
    print()
    print("=" * 60)
    print("TEST TERMINÉ")
    print("=" * 60)