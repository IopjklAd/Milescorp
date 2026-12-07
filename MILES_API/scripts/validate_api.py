"""Script de validation automatisée MILES_API v0.1.1.

Effectue des tests complets de l'API et génère des rapports.
Peut être exécuté en mode autonome ou importé comme module.
"""

import json
import sys
import subprocess
from pathlib import Path

# Configuration du chemin
API_PATH = Path(__file__).parent.parent
sys.path.insert(0, str(API_PATH))

from fastapi.testclient import TestClient
from app.main import app


def test_all_routes():
    """Tester toutes les routes de l'API."""
    client = TestClient(app)
    results = []
    
    # Routes GET
    get_routes = [
        ("GET", "/", "root"),
        ("GET", "/openapi.json", "openapi"),
        ("GET", "/api/v1/health", "health"),
        ("GET", "/api/v1/system/status", "system/status"),
        ("GET", "/api/v1/esp32/health", "esp32/health"),
        ("GET", "/api/v1/esp32/status", "esp32/status"),
        ("GET", "/api/v1/esp32/ping", "esp32/ping"),
        ("GET", "/api/v1/esp32/telemetry", "esp32/telemetry"),
        ("GET", "/api/v1/logs", "logs"),
    ]
    
    for method, route, name in get_routes:
        r = client.get(route)
        results.append({
            "route": route,
            "method": method,
            "status_code": r.status_code,
            "success": r.status_code == 200,
            "name": name,
        })
    
    # Route POST echo
    r = client.post("/api/v1/esp32/echo", json={
        "source": "MILES_API",
        "destination": "MILES_ESP32",
        "message": "Test automatisé",
        "value": 42,
        "test": True,
    })
    results.append({
        "route": "/api/v1/esp32/echo",
        "method": "POST",
        "status_code": r.status_code,
        "success": r.status_code == 200,
        "name": "esp32/echo",
    })
    
    return results


def test_database():
    """Exécuter les tests de base de données."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_database.py", "-v"],
        capture_output=True, text=True,
        cwd=API_PATH
    )
    return {
        "test_file": "tests/test_database.py",
        "returncode": result.returncode,
        "stdout": result.stdout,
        "passed": result.stdout.count("PASSED"),
        "failed": result.stdout.count("FAILED"),
    }


def check_dependencies():
    """Vérifier les dépendances."""
    result = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        capture_output=True, text=True,
        cwd=API_PATH
    )
    return {
        "pip_check": result.stdout,
        "has_issues": result.returncode != 0,
    }


def validate():
    """Exécuter toute la validation et retourner les résultats."""
    print("=" * 60)
    print("VALIDATION MILES_API v0.1.1")
    print("=" * 60)
    print()
    
    # Tests de routes
    print("1. Test des routes API...")
    route_results = test_all_routes()
    all_ok = all(r["success"] for r in route_results)
    print(f"   {'OK' if all_ok else 'ÉCHEC'} : {len(route_results)} routes testées")
    for r in route_results:
        status = "✅" if r["success"] else "❌"
        print(f"   {status} {r['name']:20s} -> HTTP {r['status_code']}")
    print()
    
    # Tests de base de données
    print("2. Tests de base de données...")
    db_results = test_database()
    db_ok = db_results["failed"] == 0
    print(f"   {'OK' if db_ok else 'ÉCHEC'} : {db_results['passed']} passés, {db_results['failed']} échoués")
    print()
    
    # Vérification dépendances
    print("3. Vérification dépendances...")
    dep_results = check_dependencies()
    dep_ok = not dep_results["has_issues"]
    print(f"   {'OK' if dep_ok else 'PROBLÈMES'} : pip check {'ok' if dep_ok else 'issues détectées'}")
    print()
    
    # Résumé
    print("=" * 60)
    all_passed = all_ok and db_ok and dep_ok
    print(f"VALIDATION {'RÉUSSIE' if all_passed else 'ÉCHEC'} !")
    print("=" * 60)
    
    return {
        "routes": route_results,
        "database": db_results,
        "dependencies": dep_results,
        "overall_success": all_passed,
    }


if __name__ == "__main__":
    result = validate()
    sys.exit(0 if result["overall_success"] else 1)