/*
 * MILES_FIRMWARE — Implémentation HttpServer
 */

#include "http_server.h"
#include <esp_random.h>
#include "json_helpers.h"
#include "hardware_config.h"

HttpServer::HttpServer(WifiManager& wifi)
  : _wifi(wifi), _server(WEB_PORT)
{
}

void HttpServer::begin() {
  // Routes historiques
  _server.on("/", HTTP_GET, std::bind(&HttpServer::handleRoot, this));
  _server.on("/api/health", HTTP_GET, std::bind(&HttpServer::handleHealth, this));
  _server.on("/api/status", HTTP_GET, std::bind(&HttpServer::handleStatus, this));
  _server.on("/api/ping", HTTP_GET, std::bind(&HttpServer::handlePing, this));
  _server.on("/api/echo", HTTP_POST, std::bind(&HttpServer::handleEcho, this));
  _server.on("/api/telemetry", HTTP_GET, std::bind(&HttpServer::handleTelemetry, this));

  // Nouvelles routes
  _server.on("/api/capabilities", HTTP_GET, std::bind(&HttpServer::handleCapabilities, this));
  _server.on("/api/sensors", HTTP_GET, std::bind(&HttpServer::handleSensors, this));

  _server.on("/api/actuators", HTTP_GET, std::bind(&HttpServer::handleActuators, this));
  _server.onNotFound(std::bind(&HttpServer::handleNotFound, this));

  _server.begin();
}

void HttpServer::handleClient() {
  _server.handleClient();
}

void HttpServer::setDistanceReading(const DistanceReading& r) {
  _lastDistance = r;
}

void HttpServer::setButtonReading(const ButtonReading& r) {
  _lastButton = r;
}

// ---------------------------------------------------------------------------
// Handlers
// ---------------------------------------------------------------------------

void HttpServer::handleRoot() {
  _requestCount++;
  String html;
  html += F("<!DOCTYPE html><html><head><meta charset='utf-8'><title>MILES_FIRMWARE</title></head><body>");
  html += F("<h1>MILES_FIRMWARE</h1>");
  html += F("<p>Version: "); html += FIRMWARE_VERSION; html += F("</p>");
  html += F("<p>Routes: <a href='/api/health'>/api/health</a>, <a href='/api/status'>/api/status</a>, ");
  html += F("<a href='/api/ping'>/api/ping</a>, <a href='/api/telemetry'>/api/telemetry</a>, ");
  html += F("<a href='/api/actuators'>/api/actuators</a>, <a href='/api/sensors'>/api/sensors</a>, <a href='/api/capabilities'>/api/capabilities</a></p>");
  html += F("<p>Uptime: "); html += (millis()); html += F(" ms</p>");
  html += F("</body></html>");
  _server.send(200, F("text/html; charset=utf-8"), html);
}

void HttpServer::handleHealth() {
  _requestCount++;
  String json = buildHealthJson();
  _server.send(200, F("application/json"), json);
}

String HttpServer::buildHealthJson() {
  String ip = _wifi.info().connected ? _wifi.info().localIP : String("non connecte");
  String statusStr = _wifi.info().connected ? F("connected") : F("disconnected");
  String uptime = String(millis());

  String json = "{";
  json += F("\"status\":\"ok\",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += jsonEscape(ip); json += F("\",");
  json += F("\"uptime_ms\":"); json += uptime; json += F(",");
  json += F("\"uptime\":\""); json += String(uptime); json += F("\",");
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\"");
  json += F("}");
  return json;
}

void HttpServer::handleStatus() {
  _requestCount++;
  String json = buildStatusJson();
  _server.send(200, F("application/json"), json);
}

String HttpServer::buildStatusJson() {
  const WifiInfo& info = _wifi.info();
  String ip = info.connected ? info.localIP : String("non connecte");
  String statusStr = info.connected ? F("connected") : F("disconnected");
  String uptime = String(millis());

  String json = "{";
  json += F("\"device_id\":\""); json += jsonEscape(info.macAddress); json += F("\",");
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\",");
  json += F("\"chip\":\""); json += jsonEscape(info.chipModel); json += F("\",");
  json += F("\"chip_cores\":"); json += info.chipCores; json += F(",");
  json += F("\"chip_revision\":"); json += info.chipRevision; json += F(",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += jsonEscape(ip); json += F("\",");
  json += F("\"gateway\":\""); json += jsonEscape(info.gatewayIP); json += F("\",");
  json += F("\"subnet_mask\":\""); json += jsonEscape(info.subnetMask); json += F("\",");
  json += F("\"mac_address\":\""); json += jsonEscape(info.macAddress); json += F("\",");
  json += F("\"rssi\":"); json += info.rssi; json += F(",");
  json += F("\"wifi_channel\":"); json += info.channel; json += F(",");
  json += F("\"uptime_ms\":"); json += uptime; json += F(",");
  json += F("\"uptime\":\""); json += String(uptime); json += F("\",");
  json += F("\"connect_time_ms\":"); json += info.connectDurationMs; json += F(",");
  json += F("\"free_heap\":"); json += ESP.getFreeHeap(); json += F(",");
  json += F("\"request_count\":"); json += _requestCount; json += F(",");
  json += F("\"reconnect_count\":"); json += _wifi.counters().reconnectCount; json += F(",");
  json += F("\"reconnect_attempts\":"); json += _wifi.counters().reconnectAttempts;
  json += F("}");
  return json;
}

void HttpServer::handlePing() {
  _requestCount++;
  String json = F("{\"ping\":\"ok\",\"timestamp_ms\":");
  json += millis();
  json += F("}");
  _server.send(200, F("application/json"), json);
}

void HttpServer::handleEcho() {
  _requestCount++;
  String body = _server.arg("plain");

  if (body.length() == 0) {
    _server.send(400, F("application/json"), F("{\"error\":\"corps vide\"}"));
    return;
  }

  if (body.length() > MAX_JSON_BODY) {
    _server.send(413, F("application/json"), F("{\"error\":\"corps trop volumineux\"}"));
    return;
  }

  if (!isValidJSON(body)) {
    _server.send(400, F("application/json"), F("{\"error\":\"JSON invalide\"}"));
    return;
  }

  String json = F("{\"echo\":");
  json += body;
  json += F(",\"received_ms\":");
  json += millis();
  json += F("}");

  _server.send(200, F("application/json"), json);
}

void HttpServer::handleTelemetry() {
  _requestCount++;
  _telemetryCounter++;
  const WifiInfo& info = _wifi.info();
  String ip = info.connected ? info.localIP : String("non connecte");
  String statusStr = info.connected ? F("connected") : F("disconnected");
  String uptime = String(millis());

  String json = "{";
  json += F("\"telemetry\":\"ok\",");
  json += F("\"counter\":"); json += _telemetryCounter; json += F(",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += jsonEscape(ip); json += F("\",");
  json += F("\"rssi\":"); json += info.rssi; json += F(",");
  json += F("\"wifi_channel\":"); json += info.channel; json += F(",");
  json += F("\"uptime_ms\":"); json += uptime; json += F(",");
  json += F("\"uptime\":\""); json += uptime; json += F("\",");
  json += F("\"free_heap\":"); json += ESP.getFreeHeap(); json += F(",");
  json += F("\"button_diag\":{\"gpio\":"); json += PIN_BUTTON;
  json += F(",\"xshut_gpio\":"); json += PIN_VL53_XSHUT;
  json += F(",\"volume_test\":"); json += MILES_VOLUME_TEST ? "true" : "false";
  json += F(",\"raw_level\":"); json += _buttonDiag.rawLow ? 0 : 1;
  json += F(",\"stable_pressed\":");
  if (_lastButton.available && _lastButton.valid) json += _lastButton.reading;
  else json += "null";
  json += F(",\"samples\":"); json += _buttonDiag.samples;
  json += F(",\"raw_edges\":"); json += _buttonDiag.rawEdges;
  json += F(",\"presses\":"); json += _buttonDiag.presses;
  json += F(",\"releases\":"); json += _buttonDiag.releases;
  json += F(",\"sampled_at_ms\":"); json += _buttonDiag.sampledAt;
  json += F(",\"max_gap_ms\":"); json += _buttonDiag.maxGap;
  json += F("},\"simulated\":false");
  json += F("}");

  _server.send(200, F("application/json"), json);
}

void HttpServer::handleCapabilities() {
  _requestCount++;
  String json = buildCapabilitiesJson();
  _server.send(200, F("application/json"), json);
}

String HttpServer::buildCapabilitiesJson() {
  String json = "{";
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\",");
  json += F("\"capabilities\":[");
  json += F("\"wifi-sta\",\"http-server\",\"json-api\",\"vl53l3cx-distance\",\"button-digital\",\"pir-motion\",\"ir-emitter\",\"led-output\"");
  json += F("],");
  json += F("\"routes\":[\"/\",\"/api/health\",\"/api/status\",\"/api/ping\",\"/api/echo\",\"/api/telemetry\",\"/api/capabilities\",\"/api/sensors\",\"/api/actuators\"],");
  json += F("\"sensors\":[\"distance_01\",\"button_01\",\"motion_01\"],");
  json += F("\"ir_enabled\":"); json += _outputs.armed ? "true," : "false,";
  json += F("\"led_enabled\":true,\"motion_gpio\":"); json += PIN_PIR; json += ",";
  json += F("\"motion_enabled\":"); json += MILES_PIR_FITTED ? "true," : "false,";
  json += F("\"i2c_addr\":\"0x29\",");
  json += F("\"i2c_freq_hz\":"); json += VL53_I2C_FREQ; json += F(",");
  json += F("\"button_gpio\":"); json += PIN_BUTTON; json += F(",");
  json += F("\"ir_gpio\":"); json += PIN_IR; json += F(",");
  json += F("\"led_gpio\":"); json += PIN_LED;
  json += F("}");
  return json;
}

void HttpServer::handleActuators() {
  ++_requestCount;
  String json = F("{\"led\":{\"commanded_on\":");
  json += _outputs.led ? "true" : "false";
  json += F("},\"ir\":{\"armed\":"); json += _outputs.armed ? "true" : "false";
  json += F(",\"busy\":"); json += _outputs.busy ? "true" : "false";
  json += F(",\"fault\":"); json += _outputs.fault ? "true" : "false";
  json += F(",\"submitted\":"); json += _outputs.submitted;
  json += F(",\"completed_local\":"); json += _outputs.completed;
  json += F(",\"received\":null}}");
  _server.send(200, F("application/json"), json);
}

void HttpServer::handleSensors() {
  _requestCount++;
  String json = buildSensorsJson();
  _server.send(200, F("application/json"), json);
}

static void appendBinary(String& json, const char* id, const ButtonReading& row,
                         unsigned long now, const MotionReading* motion) {
  const bool stale = elapsed_ms(row.sampled_at_ms, now, SENSOR_STALE_THRESHOLD_MS);
  const bool usable = row.available && row.valid && !stale;
  json += F(",{\"id\":\""); json += id;
  json += F("\",\"type\":\"binary\",\"unit\":\"1\",\"online\":");
  json += row.available ? "true" : "false";
  json += F(",\"reading\":");
  if (usable) json += row.reading;
  else json += "null";
  json += F(",\"validity\":\"");
  json += !row.available ? "unavailable" : stale ? "stale" : row.valid ? "valid" : "invalid";
  json += F("\",\"sequence\":");
  if (row.available) json += row.sequence;
  else json += "null";
  json += F(",\"sampled_at_ms\":");
  if (row.available) json += row.sampled_at_ms;
  else json += "null";
  json += F(",\"age_ms\":");
  if (row.available) json += now - row.sampled_at_ms;
  else json += "null";
  if (motion) {
    json += F(",\"changed_at_ms\":");
    if (row.available && motion->changed) json += motion->changed_at_ms;
    else json += "null";
  }
  json += F(",\"error\":");
  if (row.error.length()) {
    json += "\"";
    json += jsonEscape(row.error);
    json += "\"";
  } else json += "null";
  json += "}";
}

String HttpServer::buildSensorsJson() {
  unsigned long now = millis();
  String uptime_ms = String(now);

  // Stable random boot identifier, independent of Wi-Fi.
  String device_id = _wifi.info().macAddress;
  if (device_id.length() == 0) device_id = "esp32_unknown";
  static const String boot_id =
      String("boot-") +
      String(esp_random(), HEX) + "-" +
      String(esp_random(), HEX) + "-" +
      String(esp_random(), HEX) + "-" +
      String(esp_random(), HEX);

  String json = "{";
  json += F("\"schema_version\":\"1.1\",");
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\",");
  json += F("\"device_id\":\""); json += jsonEscape(device_id); json += F("\",");
  json += F("\"boot_id\":\""); json += jsonEscape(boot_id); json += F("\",");
  json += F("\"uptime_ms\":"); json += uptime_ms; json += F(",");
  json += F("\"sensors\":[");

  // --- Capteur de distance ---
  json += F("{");
  json += F("\"id\":\"distance_01\",");
  json += F("\"type\":\"distance\",");
  json += F("\"online\":");
  json += _lastDistance.available ? F("true") : F("false");
  json += F(",");
  json += F("\"reading\":");
  if (_lastDistance.available && _lastDistance.valid && !elapsed_ms(_lastDistance.sampled_at_ms, now, SENSOR_STALE_THRESHOLD_MS)) {
    json += _lastDistance.distance_mm;
  } else {
    json += F("null");
  }
  json += F(",");
  json += F("\"unit\":\"mm\",");
  json += F("\"validity\":\"");
  if (!_lastDistance.available) json += F("unavailable");
  else if (elapsed_ms(_lastDistance.sampled_at_ms, now, SENSOR_STALE_THRESHOLD_MS)) json += F("stale");
  else if (!_lastDistance.valid) json += F("invalid");
  else json += F("valid");
  json += F("\",");
  json += F("\"sequence\":");
  if (_lastDistance.available) json += _lastDistance.sequence;
  else json += F("null");
  json += F(",");
  json += F("\"sampled_at_ms\":");
  if (_lastDistance.available) json += _lastDistance.sampled_at_ms;
  else json += F("null");
  json += F(",");
  json += F("\"age_ms\":");
  if (_lastDistance.available) json += (now - _lastDistance.sampled_at_ms);
  else json += F("null");
  json += F(",");
  json += F("\"range_status\":");
  if (_lastDistance.available && _lastDistance.range_status != 255) {
    json += _lastDistance.range_status;
  } else {
    json += F("null");
  }
  json += F(",");
  json += F("\"error\":");
  if (_lastDistance.error.length() == 0) {
    json += F("null");
  } else {
    json += F("\"");
    json += jsonEscape(_lastDistance.error);
    json += F("\"");
  }
  json += F("}");

  appendBinary(json, "button_01", _lastButton, now, nullptr);
  appendBinary(json, "motion_01", _lastMotion, now, &_lastMotion);
  json += F("]}");
  return json;
}

void HttpServer::handleNotFound() {
  _requestCount++;
  String message = F("{\"error\":\"route introuvable\",\"path\":\"");
  message += jsonEscape(_server.uri());
  message += F("\"}");
  _server.send(404, F("application/json"), message);
}
