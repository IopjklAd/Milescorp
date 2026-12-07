"""Configuration des tests pour l'API MILES."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def test_client():
    """Fixture qui crée un client de test pour l'application FastAPI."""
    with TestClient(app) as client:
        yield client
