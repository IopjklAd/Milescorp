#!/usr/bin/env python3
"""
Script de test d'intégration pour MILES_API.

Ce script permet de tester l'API MILES et, indirectement, l'ESP32 physique.
Il doit être exécuté uniquement lorsque l'ESP32 est réellement accessible.

Usage :
    python scripts/test_integration.py --ip 192.168.1.90 --port 8000
    python scripts/test_integration.py --ip 192.168.1.90 --port 8000 --export results.csv
"""

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from statistics import median
from typing import Any


DEFAULT_API_PORT = 8000
REQUEST_COUNT = 100
INTERVAL_MS = 500
TIMEOUT_S = 5.0


def http_get(url, timeout=TIMEOUT_S):
    """Effectue une requête GET HTTP et retourne (status, body, latency_ms, error)."""
    start = time.monotonic()
    try:
        req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            latency = (time.monotonic() - start) * 1000.0
            return resp.status, body, latency, None
    except Exception as exc:
        latency = (time.monotonic() - start) * 1000.0
        return None, "", latency, str(exc)


def http_post(url, body, timeout=TIMEOUT_S):
    """Effectue une requête POST HTTP et retourne (status, body, latency_ms, error)."""
    start = time.monotonic()
    try:
        data = body.encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_body = resp.read().decode("utf-8", errors="replace")
            latency = (time.monotonic() - start) * 1000.0
            return resp.status, resp_body, latency, None
    except Exception as exc:
        latency = (time.monotonic() - start) * 1000.0
        return None, "", latency, str(exc)


def percentile_95(sorted_values):
    """Calcule le 95e percentile d'une liste triée."""
    if not sorted_values:
        return 0.0
    n = len(sorted_values)
    idx = max(0, min(n - 1, int(__import__("math").ceil(0.95 * n)) - 1))
    return sorted_values[idx]


def test_route(url, label, results):
    """Teste une route GET et enregistre le résultat."""
    status, body, latency, error = http_get(url)
    ok = status is not None and 200 <= status < 300
    results.append({
        "route": label,
        "status": status,
        "latency_ms": round(latency, 3),
        "ok": ok,
        "error": error or "",
        "body_preview": body[:200],
    })
    return ok


def test_echo(base_url):
    """Teste la route POST /api/v1/esp32/echo."""
    url = base_url + "/api/v1/esp32/echo"
    payload = '{"test":"wifi_diag","value":42}'
    status, body, latency, error = http_post(url, payload)
    ok = status is not None and 200 <= status < 300
    content_ok = False

    if ok:
        try:
            parsed = json.loads(body)
            echo_val = parsed.get("echo")
            content_ok = echo_val == json.loads(payload)
        except (json.JSONDecodeError, ValueError, TypeError):
            content_ok = False

    print(f"  /api/v1/esp32/echo : status={status} latence={latency:.1f}ms "
          f"corps_renvoye={content_ok} erreur={error or '-'}")
    return ok and content_ok


def run_stress_test(base_url, results):
    """Effectue REQUEST_COUNT requêtes sur /api/v1/esp32/ping espacées de INTERVAL_MS."""
    latencies = []
    successes = 0
    failures = 0
    interruptions = 0
    last_ok = True

    print(f"\nTest de charge : {REQUEST_COUNT} requêtes sur /api/v1/esp32/ping "
          f"(intervalle {INTERVAL_MS} ms)")

    for i in range(REQUEST_COUNT):
        url = base_url + "/api/v1/esp32/ping"
        start = time.monotonic()
        status, body, latency, error = http_get(url)
        ok = status is not None and 200 <= status < 300

        if ok:
            successes += 1
            latencies.append(latency)
            if not last_ok:
                interruptions += 1
            last_ok = True
        else:
            failures += 1
            latencies.append(latency)
            if last_ok:
                interruptions += 1
            last_ok = False

        status_str = "OK" if ok else f"ECHEC ({error})"
        print(f"  [{i + 1:3d}/{REQUEST_COUNT}] {status_str} latence={latency:.1f}ms")

        elapsed = (time.monotonic() - start) * 1000.0
        remaining = (INTERVAL_MS - elapsed) / 1000.0
        if remaining > 0:
            time.sleep(remaining)

    if latencies:
        latencies_sorted = sorted(latencies)
        p95 = percentile_95(latencies_sorted)
        avg = sum(latencies) / len(latencies)
        med = median(latencies)
        pmin = latencies_sorted[0]
        pmax = latencies_sorted[-1]
    else:
        p95 = avg = med = pmin = pmax = 0.0

    total = successes + failures
    success_rate = (successes / total * 100.0) if total else 0.0
    failure_rate = (failures / total * 100.0) if total else 0.0

    print(f"\nRésultats du test de charge :")
    print(f"  Requêtes totales : {total}")
    print(f"  Réussies : {successes} ({success_rate:.1f}%)")
    print(f"  Échouées : {failures} ({failure_rate:.1f}%)")
    print(f"  Interruptions détectées : {interruptions}")
    print(f"  Latence min : {pmin:.1f} ms")
    print(f"  Latence max : {pmax:.1f} ms")
    print(f"  Latence moyenne : {avg:.1f} ms")
    print(f"  Latence médiane : {med:.1f} ms")
    print(f"  95e percentile : {p95:.1f} ms")

    return {
        "total": total,
        "successes": successes,
        "failures": failures,
        "success_rate": round(success_rate, 2),
        "failure_rate": round(failure_rate, 2),
        "interruptions": interruptions,
        "latency_min_ms": round(pmin, 3),
        "latency_max_ms": round(pmax, 3),
        "latency_avg_ms": round(avg, 3),
        "latency_median_ms": round(med, 3),
        "latency_p95_ms": round(p95, 3),
        "latencies_ms": [round(l, 3) for l in latencies],
    }


def export_csv(results, stress_stats, filename="wifi_test_results.csv"):
    """Exporte les résultats dans un fichier CSV."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["route", "status", "latency_ms", "ok", "error", "body_preview"])
        for r in results:
            writer.writerow([
                r["route"], r["status"], r["latency_ms"], r["ok"],
                r["error"], r["body_preview"],
            ])
        writer.writerow([])
        writer.writerow(["STATISTIQUES", "", "", "", "", ""])
        writer.writerow(["metrique", "valeur", "", "", "", ""])
        for key, val in stress_stats.items():
            if key != "latencies_ms":
                writer.writerow([key, val, "", "", "", ""])
        writer.writerow([])
        writer.writerow(["LATENCES_BRUTES_MS", "", "", "", "", ""])
        for v in stress_stats.get("latencies_ms", []):
            writer.writerow([v, "", "", "", "", ""])
    print(f"\nRésultats exportés vers : {filename}")


def main():
    parser = argparse.ArgumentParser(
        description="Script de test d'intégration pour MILES_API."
    )
    parser.add_argument(
        "--ip", required=True, help="Adresse IP de l'API MILES (ex: 127.0.0.1)"
    )
    parser.add_argument(
        "--port", type=int, default=DEFAULT_API_PORT, help="Port de l'API (défaut: 8000)"
    )
    parser.add_argument(
        "--export", default="wifi_test_results.csv",
        help="Fichier CSV de export (défaut: wifi_test_results.csv)"
    )
    args = parser.parse_args()

    base_url = f"http://{args.ip}:{args.port}"

    print("=" * 60)
    print("MILES_API - Script de test d'intégration")
    print(f"Cible : {base_url}")
    print("=" * 60)

    results = []

    # 1. Vérification d'accessibilité
    print("\n[1] Vérification de l'accessibilité HTTP...")
    status, body, latency, error = http_get(base_url + "/")
    if status is not None and 200 <= status < 300:
        print(f"  Accessible : HTTP {status} (latence {latency:.1f} ms)")
    else:
        print(f"  ÉCHEC : {error or 'statut inconnu'}")
        print("Impossible de poursuivre les tests.")
        sys.exit(1)

    # 2. Toutes les routes API
    print("\n[2] Interrogation des routes API...")
    test_route(base_url + "/api/v1/health", "/api/v1/health", results)
    test_route(base_url + "/api/v1/system/status", "/api/v1/system/status", results)
    test_route(base_url + "/api/v1/esp32/health", "/api/v1/esp32/health", results)
    test_route(base_url + "/api/v1/esp32/status", "/api/v1/esp32/status", results)
    test_route(base_url + "/api/v1/esp32/ping", "/api/v1/esp32/ping", results)
    test_route(base_url + "/api/v1/esp32/telemetry", "/api/v1/esp32/telemetry", results)

    # 3. Test d'écho
    print("\n[3] Test POST /api/v1/esp32/echo...")
    echo_ok = test_echo(base_url)
    print(f"  Écho : {'OK' if echo_ok else 'ÉCHEC'}")

    # 4. Test de charge
    stress_stats = run_stress_test(base_url, results)

    # 5. Export CSV
    export_csv(results, stress_stats, args.export)

    print("\n" + "=" * 60)
    print("Test terminé.")
    print(f"Fichier CSV : {args.export}")
    print("=" * 60)


if __name__ == "__main__":
    main()
