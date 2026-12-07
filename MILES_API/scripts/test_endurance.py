#!/usr/bin/env python
"""Test d'endurance MILES_API v0.1.1.

Effectue des mesures de charge sur une période définie.
Peut être configuré pour une campagne de 24h ou un test préliminaire.
"""

import time
import json
import sys
import csv
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

# Configuration
TEST_DURATION = 60  # Durées des tests en secondes (60s pour test préliminaire)
OUTPUT_CSV = Path(__file__).parent.parent / "reports" / "endurance_results.csv"
INTERVAL = 60  # Mesure toutes les 60 secondes

def setup_csv():
    """Initialiser le fichier CSV de résultats."""
    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp", "cpu_percent", "ram_percent", "memory_free_mb",
            "sqlite_size_bytes", "log_size_bytes", "esp32_rssi",
            "esp32_uptime_s", "request_count", "reconnect_count",
            "api_health", "api_status", "esp32_health", "esp32_status"
        ])

def collect_metrics(client, start_time):
    """Collecter les métriques actuelles."""
    try:
        health = client.get("/api/v1/health")
        status = client.get("/api/v1/system/status")
        esp32_health = client.get("/api/v1/esp32/health")
        esp32_status = client.get("/api/v1/esp32/status")
        
        return {
            "timestamp": time.time() - start_time,
            "api_health": health.status_code,
            "api_status": status.status_code,
            "esp32_health": esp32_health.status_code,
            "esp32_status": esp32_status.status_code,
        }
    except Exception as e:
        return {
            "timestamp": time.time() - start_time,
            "api_health": "error",
            "api_status": "error",
            "esp32_health": "error",
            "esp32_status": "error",
        }

def run_test(duration=TEST_DURATION):
    """Exécuter le test d'endurance."""
    print("=" * 60)
    print(f"TEST D'ENDURANCE MILES_API v0.1.1")
    print(f"Durée : {duration} secondes")
    print(f"Intervalle de mesure : {interval}s")
    print("=" * 60)
    print()
    
    client = TestClient(app)
    start_time = time.time()
    
    # Initialiser CSV
    setup_csv()
    
    # Première mesure
    metrics = collect_metrics(client, start_time)
    write_metrics(metrics, 0)
    
    print(f"Début du test à {time.strftime('%H:%M:%S', time.localtime(start_time))}")
    print("Mesures en cours...")
    print()
    
    # Boucle de mesure
    while time.time() - start_time < duration:
        elapsed = time.time() - start_time
        # Mesure toutes les INTERVAL secondes
        if int(elapsed) % INTERVAL == 0 and int(elapsed) > 0:
            metrics = collect_metrics(client, start_time)
            write_metrics(metrics, int(elapsed))
            print(f"  Mesure à {int(elapsed)}s : API={metrics['api_health']}, ESP32={metrics['esp32_health']}")
        
        # Petite pause
        time.sleep(1)
    
    # Dernière mesure
    metrics = collect_metrics(client, start_time)
    write_metrics(metrics, int(duration))
    
    print()
    print(f"Test terminé après {int(time.time() - start_time)} secondes")
    print(f"Résultats exportés vers : {OUTPUT_CSV}")
    print("=" * 60)


def write_metrics(metrics, step):
    """Écrire les métriques dans le CSV."""
    with open(OUTPUT_CSV, "a", newline="") as f:
        writer = csv.writer(f)
        row = [
            metrics.get("timestamp", 0),
            "", "", "",  # cpu, ram, memory (non mesurés ici)
            "",  # sqlite_size
            "",  # log_size
            "",  # esp32_rssi
            "",  # esp32_uptime
            "",  # request_count
            "",  # reconnect_count
            metrics.get("api_health", ""),
            metrics.get("api_status", ""),
            metrics.get("esp32_health", ""),
            metrics.get("esp32_status", ""),
        ]
        writer.writerow(row)


if __name__ == "__main__":
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else TEST_DURATION
    run_test(duration)