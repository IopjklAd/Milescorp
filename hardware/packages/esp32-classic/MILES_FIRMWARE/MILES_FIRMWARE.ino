/*
 * =============================================================================
 * MILES_FIRMWARE — Firmware embarqué MILES pour ESP32 classique
 * =============================================================================
 *
 * Version : 0.1.0-dev.2
 * Cible   : ESP32 Dev Module (FQBN esp32:esp32:esp32)
 * Moniteur série : 115200 bauds
 *
 * Ce firmware requiert une adaptation de M046 et expose les routes :
 *   GET /                    — Page d'accueil (JSON)
 *   GET /api/health          — Santé simplifiée
 *   GET /api/status          — Statut détaillé (compatibilité historique)
 *   GET /api/ping            — Test de latence
 *   POST /api/echo           — Echo JSON avec validation
 *   GET /api/telemetry       — Télémétrie système
 *   GET /api/capabilities    — Capacités du firmware
 *   GET /api/sensors         — État des capteurs (contrat JSON v1.1)
 *   GET /api/actuators       — Diagnostic local LED et IR
 *
 * Architecture modulaire :
 *   - hardware_config.h       : Configuration matérielle (broches, constantes)
 *   - wifi_config.example.h   : Exemple de configuration Wi-Fi (pas de vrais identifiants)
 *   - network/wifi_manager.*  : Gestion Wi-Fi non bloquante + reconnexion
 *   - network/http_server.*   : Serveur HTTP + routes API
 *   - sensors/vl53l3cx_manager.* : Pilote VL53L3CX corrigé + gestionnaire
 *   - sensors/button_manager.*  : Gestion du bouton avec anti-rebond
 *   - actuators/ir_manager.*    : Émetteur IR (désactivé par défaut)
 *   - actuators/led_manager.*   : LED optionnelle
 *   - utils/json_helpers.*    : Helpers JSON (écho, validation)
 *
 * Aucun identifiant Wi-Fi n'est inclus dans ce dépôt.
 * Voir wifi_config.example.h pour créer votre propre wifi_config.h.
 *
 * Licence : interne MILES
 */

#include <Arduino.h>

// Inclure la configuration Wi-Fi (exemple par défaut, à remplacer par wifi_config.h)
#ifndef MILES_USE_WIFI_CONFIG
#include "wifi_config.example.h"
#else
#include "wifi_config.h"
#endif

#include "hardware_config.h"
#include "sensor_types.h"
#include "wifi_manager.h"
#include "http_server.h"
#include "vl53l3cx_manager.h"
#include "button_manager.h"
#include "ir_manager.h"
#include "motion_manager.h"
#include "led_manager.h"

// ---------------------------------------------------------------------------
// Instances des gestionnaires
// ---------------------------------------------------------------------------
WifiManager     wifiManager;
HttpServer      httpServer(wifiManager);
Vl53Manager     vl53Manager;
ButtonManager   buttonManager;
MotionManager   motionManager;
IrManager       irManager;
LedManager      ledManager;

// ---------------------------------------------------------------------------
// Variables globales
// ---------------------------------------------------------------------------
unsigned long bootTime = 0;

// ---------------------------------------------------------------------------
// SETUP
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);

  // Attendre le moniteur série (max 5 s) sans bloquer indéfiniment
  unsigned long serialWaitStart = millis();
  while (!Serial && (millis() - serialWaitStart) < 5000UL) {
    delay(10);
  }

  bootTime = millis();

  Serial.println();
  Serial.println(F("=============================================="));
  Serial.print(F("Firmware: ")); Serial.println(FIRMWARE_NAME);
  Serial.print(F("Version: ")); Serial.println(FIRMWARE_VERSION);
  Serial.print(F("Cible: ESP32 classique (esp32:esp32:esp32)"));
  Serial.println();
  Serial.println(F("MILES_FIRMWARE 0.1.0-dev.2"));
  Serial.println(F("=============================================="));
  Serial.println();

  // Initialisation des gestionnaires
  irManager.begin();
  ledManager.begin();
  wifiManager.begin();
  httpServer.begin();
  vl53Manager.begin();
  buttonManager.begin();
  motionManager.begin(MILES_PIR_FITTED);

  Serial.println();
  Serial.println(F("MILES_FIRMWARE initialisé."));
  Serial.print(F("Routes HTTP : "));
  Serial.println(F("/ /api/health /api/status /api/ping /api/echo /api/telemetry /api/capabilities /api/sensors /api/actuators"));
  Serial.println(F("Wi-Fi : connexion en cours (non bloquante)"));
  Serial.println(F("VL53L3CX : initialisation sur I²C 0x29"));
  Serial.print(F("Bouton GPIO"));
  Serial.print(PIN_BUTTON);
  Serial.println(F(" INPUT_PULLUP (anti-rebond 50 ms)"));
#if MILES_SINGLE_PRESS
  Serial.println(F("M092-Q P26 single LG Volume+"));
#elif MILES_VOLUME_TEST
  Serial.println(F("M092 portable LG Volume+"));
#else
  Serial.println(F("IR : verrouillé, LED : indicateur local"));
#endif
  Serial.print(F("XSHUT GPIO "));
  Serial.println(PIN_VL53_XSHUT);
  Serial.println();
}

// ---------------------------------------------------------------------------
// LOOP
// ---------------------------------------------------------------------------
void loop() {

  // 1. Gestion Wi-Fi (connexion, reconnexion, mise à jour infos)
  wifiManager.update();

  // 2. Gestion des capteurs
  vl53Manager.update();
  buttonManager.update();
  motionManager.update();

  // 3. Gestion des actionneurs
  const auto& pir = motionManager.lastReading();
  const auto& button = buttonManager.lastReading();
#if MILES_SINGLE_PRESS
  irManager.updateSinglePress(button);
#elif MILES_VOLUME_TEST
  irManager.updateVolumeTest(button, wifiManager.isConnected());
#else
  irManager.update();
#endif
  Outputs outputs = irManager.status();
  ledManager.update(wifiManager.isConnected(), button.valid && button.reading, outputs.busy);
  outputs.led = ledManager.isOn();
  httpServer.setOutputs(outputs);
  httpServer.setMotionReading(pir);

  // 4. Pousser les lectures capteurs vers le serveur HTTP
  DistanceReading dist;
  dist.available     = vl53Manager.lastMeasurement().available;
  dist.valid         = vl53Manager.lastMeasurement().valid;
  dist.distance_mm   = vl53Manager.lastMeasurement().distance_mm;
  dist.sequence      = vl53Manager.lastMeasurement().sequence;
  dist.sampled_at_ms = vl53Manager.lastMeasurement().sampled_at_ms;
  dist.range_status  = vl53Manager.lastMeasurement().range_status;
  dist.error         = vl53Manager.lastMeasurement().error_message;
  httpServer.setDistanceReading(dist);

  ButtonReading btn;
  btn.available      = buttonManager.lastReading().available;
  btn.valid          = buttonManager.lastReading().valid;
  btn.reading        = buttonManager.lastReading().reading;
  btn.sequence       = buttonManager.lastReading().sequence;
  btn.sampled_at_ms  = buttonManager.lastReading().sampled_at_ms;
  btn.error          = buttonManager.lastReading().error;
  httpServer.setButtonReading(btn);
  httpServer.setButtonDiagnostics(buttonManager.diagnostics());

  // 5. Traitement des requêtes HTTP
  httpServer.handleClient();

  // Petit délai non bloquant pour éviter de saturer le CPU
  delay(10);
}
