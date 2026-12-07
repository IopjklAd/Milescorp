"""Tests de la route de santé de l'API MILES.

Vérifie que GET /api/v1/health fonctionne correctement, même sans ESP32.
"""

import pytest
from fastapi.testclient import TestClient


def test_health_endpoint_returns_ok(test_client):
    """La route /api/v1/health doit retourner un statut 200 avec status='ok'."""
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "MILES_API"
    assert "version" in data
    assert "uptime_seconds" in data
    assert "esp32_online" in data
    assert isinstance(data["esp32_online"], bool)


def test_health_endpoint_works_without_esp32(test_client):
    """La route de santé doit fonctionner même si l'ESP32 est inaccessible."""
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
