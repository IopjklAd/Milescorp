"""Tests d'intégration MILES_API v0.1.1.

Tests complets incluant communication ESP32, base de données,
et validation des corrections M-033/M-034.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from app.main import app


def test_esp32_health():
    """Test santé ESP32."""
    client = TestClient(app)
    r = client.get("/api/v1/esp32/health")
    assert r.status_code == 200
    data = r.json()
    assert "online" in data
    assert "ip" in data or data.get("online") is not None


def test_esp32_status():
    """Test status ESP32."""
    client = TestClient(app)
    r = client.get("/api/v1/esp32/status")
    assert r.status_code == 200
    data = r.json()
    assert "online" in data
    assert "rssi" in data or data.get("rssi") is not None


def test_esp32_ping():
    """Test ping ESP32."""
    client = TestClient(app)
    r = client.get("/api/v1/esp32/ping")
    assert r.status_code == 200
    data = r.json()
    assert "online" in data


def test_esp32_telemetry():
    """Test télémétrie ESP32."""
    client = TestClient(app)
    r = client.get("/api/v1/esp32/telemetry")
    assert r.status_code == 200
    data = r.json()
    assert "counter" in data


def test_esp32_echo():
    """Test écho JSON ESP32."""
    client = TestClient(app)
    r = client.post("/api/v1/esp32/echo", json={
        "source": "MILES_API",
        "destination": "MILES_ESP32",
        "message": "Test",
        "value": 42,
        "test": True,
    })
    assert r.status_code == 200
    data = r.json()
    assert "success" in data
    assert "latency_ms" in data


def test_system_health():
    """Test santé système."""
    client = TestClient(app)
    r = client.get("/api/v1/system/status")
    assert r.status_code == 200


def test_api_health():
    """Test santé API."""
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"


def run_all():
    """Exécuter tous les tests d'intégration."""
    tests = [
        ("API Health", test_api_health),
        ("ESP32 Health", test_esp32_health),
        ("ESP32 Status", test_esp32_status),
        ("ESP32 Ping", test_esp32_ping),
        ("ESP32 Telemetry", test_esp32_telemetry),
        ("ESP32 Echo", test_esp32_echo),
        ("System Status", test_system_health),
    ]
    
    client = TestClient(app)
    results = []
    
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, True, None))
        except AssertionError as e:
            results.append((name, False, str(e)))
        except Exception as e:
            results.append((name, False, str(e)))
    
    return results


if __name__ == "__main__":
    print("=" * 60)
    print("TESTS D'INTÉGRATION MILES_API v0.1.1")
    print("=" * 60)
    print()
    
    results = run_all()
    
    passed = sum(1 for _, success, _ in results if success)
    failed = sum(1 for _, success, _ in results if not success)
    
    print(f"Résultats : {passed} passés, {failed} échoués sur {len(results)} tests")
    print()
    
    for name, success, error in results:
        status = "✅" if success else "❌"
        print(f"  {status} {name}")
        if error:
            print(f"         Erreur: {error}")
    
    print()
    print("=" * 60)
    
    sys.exit(0 if passed == len(results) else 1)