/*
 * MILES_FIRMWARE — Serveur HTTP
 * =============================
 *
 * Gère les routes HTTP de l'API embarquée.
 * Routes historiques préservées :
 *   GET /, GET /api/health, GET /api/status, GET /api/ping,
 *   POST /api/echo, GET /api/telemetry
 * Nouvelles routes :
 *   GET /api/capabilities, GET /api/sensors
 */

#ifndef MILES_HTTP_SERVER_H
#define MILES_HTTP_SERVER_H

#include <Arduino.h>
#include <WebServer.h>
#include "hardware_config.h"
#include "wifi_manager.h"
#include "sensor_types.h"

class HttpServer {
public:
  HttpServer(WifiManager& wifi);

  // Initialisation (appelée depuis setup)
  void begin();

  // Traitement non bloquant (appelée depuis loop)
  void handleClient();

  // Définir les lectures capteurs (appelée depuis loop)
  void setDistanceReading(const DistanceReading& r);
  void setButtonReading(const ButtonReading& r);

  void setButtonDiagnostics(const ButtonDiagnostics& d) { _buttonDiag = d; }
  void setMotionReading(const MotionReading& r) { _lastMotion = r; }
  void setOutputs(const Outputs& out) { _outputs = out; }

  // Compteur de requêtes
  unsigned int requestCount() const { return _requestCount; }

private:
  WifiManager& _wifi;
  WebServer    _server;
  unsigned int _requestCount = 0;

  DistanceReading _lastDistance;
  ButtonReading   _lastButton;
  ButtonDiagnostics _buttonDiag;
  MotionReading   _lastMotion;
  Outputs         _outputs;
  void handleActuators();

  // Compteur de requêtes de télémétrie (correspond au champ "counter" du contrat)
  unsigned int _telemetryCounter = 0;

  // Handlers
  void handleRoot();
  void handleHealth();
  void handleStatus();
  void handlePing();
  void handleEcho();
  void handleTelemetry();
  void handleCapabilities();
  void handleSensors();
  void handleNotFound();

  // Helpers de génération JSON
  String buildHealthJson();
  String buildStatusJson();
  String buildPingJson();
  String buildTelemetryJson();
  String buildCapabilitiesJson();
  String buildSensorsJson();
  String buildEchoJson(const String& body);
};

#endif // MILES_HTTP_SERVER_H
