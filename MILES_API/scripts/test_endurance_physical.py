#!/usr/bin/env python
"""Endurance test physique MILES_API v0.1.1 - Horloge monotone et échéances absolues.
Effectue des mesures toutes les 60 secondes pendant 24 heures en utilisant
de véritables requêtes HTTP vers le serveur uvicorn et l'ESP32 physique.
"""

import sys
import time
import csv
import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

CSV_PATH = Path(r'C:\Users\iopjk\Documents\GitHub\Milescorp\MILES_API\reports\endurance_physical.csv')
DURATION = 86400  # 24 hours
INTERVAL = 60  # seconds between measurements
SERVER_URL = 'http://127.0.0.1:8000'
ESP32_URL = 'http://192.168.1.90'


def get_api_health():
    """Retourne (status_code, latency_ms) ou (0, None) en cas d'erreur.
    Limite la durée de la requête à 5 secondes."""
    try:
        start = time.monotonic()
        with urllib.request.urlopen(SERVER_URL + '/api/v1/health', timeout=5) as resp:
            latency = (time.monotonic() - start) * 1000
            return resp.status, latency
    except Exception:
        return 0, None


def get_esp32_status():
    """Retourne (status_code, rssi, uptime, free_heap, wifi_channel) ou zéros en cas d'erreur."""
    try:
        with urllib.request.urlopen(ESP32_URL + '/api/status', timeout=5) as resp:
            data = json.loads(resp.read().decode())
            return resp.status, data.get('rssi'), data.get('uptime'), data.get('free_heap'), data.get('wifi_channel')
    except Exception:
        return 0, 0, 0, 0, 0


def setup_csv():
    with open(CSV_PATH, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp_utc', 'elapsed_s', 'measurement_n',
                         'api_health_status', 'api_health_latency',
                         'esp32_status_code', 'esp32_rssi', 'esp32_uptime',
                         'esp32_free_heap', 'esp32_wifi_channel',
                         'api_latency_ms', 'reconnections',
                         'missed_deadlines', 'processing_time_ms'])


def main():
    print('ENDURANCE M-035: 24h - Version avec horloge monotone')
    print('Duree:', DURATION // 3600, 'h, intervalle:', INTERVAL, 's')
    print('Principe: horloge monotone + échéances absolues (time.monotonic)')
    print()
    
    # Verify server
    try:
        with urllib.request.urlopen(SERVER_URL + '/api/v1/health', timeout=5) as resp:
            print('Serveur uvicorn OK -', resp.status)
    except Exception as e:
        print('Serveur inaccessible:', e)
        return
    
    setup_csv()
    print('Debut test endurance. CSV:', CSV_PATH)
    print('Appuyez sur Ctrl+C pour arreter')
    print()
    
    start_time = time.monotonic()  # T0 = horloge monotone
    deadline = start_time  # prochaine échéance
    measurement_n = 0
    missed_deadlines = 0
    reconnections = 0
    
    # First measurement at 0s (T0)
    api_status, api_latency = get_api_health()
    esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel = get_esp32_status()
    
    elapsed_0 = 0.0
    with open(CSV_PATH, 'a', newline='') as f:
        writer = csv.writer(f)
        # Vider le tampon immédiatement
        f.flush()
        writer.writerow([
            datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            round(elapsed_0, 3),
            measurement_n,
            api_status, api_latency,
            esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel,
            api_latency, reconnections, 0,  # missed_deadlines, processing_time_ms
        ])
    # Force flush du fichier
    f.flush()
    print('Mesure 0 en 0.0s enregistree (T0 = horloge monotone)')
    measurement_n = 1
    
    # Main loop with absolute deadline scheduling
    try:
        while time.monotonic() - start_time < DURATION:
            # Calculate next deadline: T0 + measurement_n * INTERVAL
            # Actually, we want measurements at 0, INTERVAL, 2*INTERVAL, ...
            # So measurement_n should be at time = measurement_n * INTERVAL after start
            target_time = start_time + measurement_n * INTERVAL
            current_time = time.monotonic()
            
            # If we're past the deadline, wait only the remaining time
            if current_time < target_time:
                time_to_sleep = target_time - current_time
                # Sleep the full remaining time without arbitrary cap.
                # Use short sleeps to avoid blocking indefinitely if something goes wrong.
                elapsed_since_start = time.monotonic() - start_time
                # If significantly behind schedule, yield control and try to catch up
                if time_to_sleep > 100:  # > 100ms delay
                    # Sleep in chunks of max 1s to allow interrupt/checks
                    chunks = int(time_to_sleep / 1) + 1
                    for _ in range(chunks):
                        if time.monotonic() - start_time > DURATION:
                            break
                        time.sleep(min(1.0, time_to_sleep))
                        time_to_sleep = target_time - time.monotonic()
                        if time_to_sleep <= 0:
                            break
                else:
                    time.sleep(time_to_sleep)
            else:
                # We're exactly at or past the deadline
                # Brief pause before processing - no long sleep
                time.sleep(0.05)
            
            # Measure duration of processing
            process_start = time.monotonic()
            
            # Collect measurements
            api_status, api_latency = get_api_health()
            esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel = get_esp32_status()
            
            process_end = time.monotonic()
            processing_time_ms = (process_end - process_start) * 1000
            
            elapsed = time.monotonic() - start_time
            
            # Detect missed deadlines
            if elapsed > target_time:
                missed_deadlines += 1
            
            measurement_n += 1
            
            with open(CSV_PATH, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                    round(elapsed, 3),
                    measurement_n,
                    api_status, api_latency,
                    esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel,
                    api_latency, reconnections,
                    missed_deadlines,
                    processing_time_ms
                ])
            # Flush after each line
            f.flush()
            
            print('Mesure %d en %.1fs (delai: %.1fs): API=%d RSSI=%d' % (
                measurement_n, elapsed, 
                (time.monotonic() - target_time) if elapsed > target_time else 0,
                api_status, esp_rssi))
    
    except KeyboardInterrupt:
        print()
        print('Interrompu par l utilisateur')
    
    # Final measurement
    final_elapsed = round(time.monotonic() - start_time, 3)
    api_status, api_latency = get_api_health()
    esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel = get_esp32_status()
    with open(CSV_PATH, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            final_elapsed, measurement_n + 1, api_status, api_latency,
            esp_status, esp_rssi, esp_uptime, esp_free_heap, esp_channel,
            api_latency, reconnections, missed_deadlines, 0
        ])
    print()
    print('Endurance terminee: %d mesures' % measurement_n)
    print('Fichier:', CSV_PATH)
    print('Retards d\'échéance:', missed_deadlines)
    print('Intervalles: toutes les', INTERVAL, 's (horloge monotone)')


if __name__ == '__main__':
    main()