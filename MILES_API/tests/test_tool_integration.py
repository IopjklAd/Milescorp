"""Tests d'intégration de l'API MILES.

Ces tests utilisent TestClient pour simuler des requêtes HTTP vers l'API,
sans ESP32 physique. Ils vérifient que les routes fonctionnent correctement
quand le fournisseur est disponible ou indisponible.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def test_client():
    """Fixture qui crée un client de test pour l'application FastAPI."""
    with TestClient(app) as client:
        yield client


class TestHealthEndpoint:
    """Tests de la route de santé."""

    def test_health_returns_ok(self, test_client):
        """La route /api/v1/health doit retourner 200 avec status='ok'."""
        response = test_client.get("/api/v1/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "MILES_API"
        assert "version" in data
        assert "uptime_seconds" in data


class TestSystemStatusEndpoint:
    """Tests de la route /api/v1/system/status."""

    def test_system_status_returns(self, test_client):
        """La route /api/v1/system/status doit retourner un statut cohérent."""
        response = test_client.get("/api/v1/system/status")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data
        assert "uptime_seconds" in data
        assert "version" in data
        assert "esp32_online" in data
        assert "database_path" in data
        assert "database_accessible" in data


class TestESP32Endpoints:
    """Tests des routes ESP32."""

    def test_health_endpoint(self, test_client):
        """La route /api/v1/esp32/health doit retourner une réponse valide."""
        response = test_client.get("/api/v1/esp32/health")
        assert response.status_code == 200

        data = response.json()
        assert "online" in data
        assert "ip" in data
        assert "port" in data

    def test_status_endpoint(self, test_client):
        """La route /api/v1/esp32/status doit retourner une réponse valide."""
        response = test_client.get("/api/v1/esp32/status")
        assert response.status_code == 200

        data = response.json()
        assert "online" in data
        assert "ip" in data
        assert "device_id" in data
        assert "reconnect_count" in data
        assert "reconnect_attempts" in data

    def test_ping_endpoint(self, test_client):
        """La route /api/v1/esp32/ping doit retourner une réponse valide."""
        response = test_client.get("/api/v1/esp32/ping")
        assert response.status_code == 200

        data = response.json()
        assert "online" in data

    def test_echo_endpoint(self, test_client):
        """La route POST /api/v1/esp32/echo doit renvoyer les données envoyées."""
        payload = {
            "source": "MILES_API",
            "destination": "MILES_ESP32",
            "message": "Test de communication",
            "value": 42,
            "test": True,
        }
        response = test_client.post("/api/v1/esp32/echo", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert "success" in data
        assert "latency_ms" in data
        assert "sent" in data
        assert "received" in data
        assert "verified" in data

    def test_echo_invalid_json(self, test_client):
        """Un corps non-JSON doit être rejeté avec 422."""
        response = test_client.post(
            "/api/v1/esp32/echo",
            content="not json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422


class TestTelemetryEndpoint:
    """Tests de la route /api/v1/esp32/telemetry."""

    def test_telemetry_endpoint(self, test_client):
        """La route /api/v1/esp32/telemetry doit retourner une réponse valide."""
        response = test_client.get("/api/v1/esp32/telemetry")
        assert response.status_code == 200

        data = response.json()
        assert "telemetry" in data
        assert "counter" in data
        assert "wifi_channel" in data


class TestLogsEndpoint:
    """Tests de la route /api/v1/logs."""

    def test_logs_endpoint(self, test_client):
        """La route /api/v1/logs doit retourner une liste (éventuellement vide)."""
        response = test_client.get("/api/v1/logs")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)