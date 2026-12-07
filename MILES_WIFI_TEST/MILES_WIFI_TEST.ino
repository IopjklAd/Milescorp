/*
 * =============================================================================
 * MILES_WIFI_TEST - Firmware de diagnostic Wi-Fi pour ESP32-S3
 * =============================================================================
 *
 * Ce firmware est un outil de diagnostic autonome destiné à vérifier le
 * bon fonctionnement de la communication Wi-Fi entre un ESP32-S3 et un PC
 * hôte (Debian 13 ou autre). Il est indépendant du reste du projet MILES
 * et ne doit pas être fusionné avec le firmware principal.
 *
 * Fichiers associés :
 *   - wifi_config.h      : identifiants Wi-Fi (EXCLU de Git)
 *   - wifi_config.example.h : exemple de configuration
 *   - test_wifi.py       : script de test côté PC (Debian)
 *   - README.md          : documentation d'utilisation
 *
 * Auteur : MILES Team
 * Version : 1.2.1
 * Licence : interne MILES
 */

#include "wifi_config.h"
#include <WiFi.h>
#include <WebServer.h>

// ---------------------------------------------------------------------------
// Constantes du firmware
// ---------------------------------------------------------------------------
static const char FIRMWARE_NAME[]    = "MILES_WIFI_TEST";
static const char FIRMWARE_VERSION[] = "1.2.1";

// Identifiant du chip obtenu dynamiquement via ESP.getChipModel()
// (remplace la constante codée en dur "ESP32-S3")
static const char CHIP_MODEL_FALLBACK[] = "ESP32-S3";

static const uint16_t WEB_PORT               = 80;
static const unsigned long CONNECT_TIMEOUT_MS = 30000UL;   // délai max connexion initiale
static const unsigned long RECONNECT_INTERVAL_MS = 10000UL; // intervalle reconnexion
static const size_t MAX_JSON_BODY = 1024;                   // taille max corps JSON POST

// ---------------------------------------------------------------------------
// Variables d'état globales
// ---------------------------------------------------------------------------
bool wifiConnected       = false;
bool wifiEverConnected   = false;
unsigned int reconnectAttempts = 0;   // tentatives de reconnexion lancées
unsigned int reconnectCount   = 0;    // reconnexions réellement réussies
unsigned int requestCount   = 0;      // compteur de toutes les requêtes HTTP

unsigned long bootTime       = 0;
unsigned long connectStartTime = 0;
unsigned long connectDurationMs = 0;
unsigned long lastReconnectAttempt = 0;

String localIP;
String macAddress;
String gatewayIP;
String subnetMask;
int rssi         = 0;
int wifiChannel  = 0;
String chipModel = String(CHIP_MODEL_FALLBACK);
int chipCores    = 0;
int chipRevision = 0;

WebServer server(WEB_PORT);

// ---------------------------------------------------------------------------
// Prototypes
// ---------------------------------------------------------------------------
void handleRoot();
void handleHealth();
void handleStatus();
void handlePing();
void handleEcho();
void handleTelemetry();
void handleNotFound();

void updateWiFiInfo();
bool attemptWiFiConnect();
void printWiFiInfo();
String escapeJSON(const String& s);
String buildUptimeString(unsigned long ms);
size_t freeHeap();
bool isValidJSON(const String& s);
void jsonEscapeHelper(const String& s, String& out);

// Déclaration anticipée pour HTML_PAGE (défini plus bas)
extern const char HTML_PAGE[] PROGMEM;

// =============================================================================
// SETUP
// =============================================================================
void setup() {
  Serial.begin(115200);
  // Attendre le moniteur série (max 5 s) sans bloquer indéfiniment
  unsigned long serialWaitStart = millis();
  while (!Serial && (millis() - serialWaitStart) < 5000UL) {
    delay(10);
  }

  bootTime = millis();
  connectStartTime = bootTime;

  Serial.println();
  Serial.println(F("=============================================="));
  Serial.print(F("Firmware: ")); Serial.println(FIRMWARE_NAME);
  Serial.print(F("Version: ")); Serial.println(FIRMWARE_VERSION);
  Serial.print(F("Model: ")); Serial.println(CHIP_MODEL_FALLBACK);
  Serial.println(F("=============================================="));
  Serial.println(F("MILES Wi-Fi Diagnostic - Demo"));
  Serial.println();

  // Configuration Wi-Fi en mode Station
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print(F("Connexion a "));
  Serial.println(WIFI_SSID);

  // Routes HTTP
  server.on("/", HTTP_GET, handleRoot);
  server.on("/api/health", HTTP_GET, handleHealth);
  server.on("/api/status", HTTP_GET, handleStatus);
  server.on("/api/ping", HTTP_GET, handlePing);
  server.on("/api/echo", HTTP_POST, handleEcho);
  server.on("/api/telemetry", HTTP_GET, handleTelemetry);
  server.onNotFound(handleNotFound);

  server.begin();
  Serial.print(F("Serveur HTTP sur le port "));
  Serial.println(WEB_PORT);

  // Première tentative de connexion (avec timeout interne dans attemptWiFiConnect)
  attemptWiFiConnect();
}

// =============================================================================
// LOOP
// =============================================================================
void loop() {
  server.handleClient();

  unsigned long now = millis();

  // Gestion de l'état Wi-Fi
  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiConnected) {
      // Nouvelle connexion etablie (ou reconnexion reussie)
      wifiConnected = true;
      connectDurationMs = now - connectStartTime;
      Serial.println();
      Serial.println(F("Wi-Fi connecte !"));
      updateWiFiInfo();    // METTRE A JOUR les infos AVANT d'afficher
      printWiFiInfo();

      // Compter comme reconnexion seulement si deja connecte auparavant
      if (wifiEverConnected) {
        reconnectCount++;
      }
      wifiEverConnected = true;
    }
    updateWiFiInfo();
  } else {
    // Deconnecte
    if (wifiConnected) {
      wifiConnected = false;
      Serial.println();
      Serial.println(F("Wi-Fi deconnecte, tentative de reconnexion..."));
    }

    // Reconnexion non bloquante
    if (now - lastReconnectAttempt >= RECONNECT_INTERVAL_MS) {
      lastReconnectAttempt = now;
      Serial.print(F("Tentative de reconnexion Wi-Fi (#"));
      Serial.print(reconnectAttempts + 1);
      Serial.println(F(")..."));
      connectStartTime = now;
      WiFi.reconnect();
      reconnectAttempts++;
    }
  }

  // Petit delai non bloquant pour eviter de saturer le CPU
  delay(10);
}

// =============================================================================
// Fonctions Wi-Fi
// =============================================================================

bool attemptWiFiConnect() {
  /*
   * Tente de se connecter au Wi-Fi avec un timeout.
   * Retourne true si connecte, false sinon (la boucle boucle ensuite).
   */
  unsigned long start = millis();
  Serial.print(F("Connexion en cours..."));
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(F("."));
    if ((millis() - start) >= CONNECT_TIMEOUT_MS) {
      Serial.println();
      Serial.println(F("Echec : delai de connexion depasse."));
      return false;
    }
  }
  Serial.println();
  wifiConnected = true;
  wifiEverConnected = true;
  connectDurationMs = millis() - connectStartTime;
  Serial.println(F("Connecte !"));
  updateWiFiInfo();
  printWiFiInfo();
  return true;
}

void updateWiFiInfo() {
  if (WiFi.status() != WL_CONNECTED) return;
  localIP   = WiFi.localIP().toString();
  gatewayIP = WiFi.gatewayIP().toString();
  subnetMask = WiFi.subnetMask().toString();
  macAddress = WiFi.macAddress();
  rssi       = WiFi.RSSI();
  wifiChannel = WiFi.channel();

  // Mise à jour des infos chip (une seule fois au premier connect)
  if (chipModel == String(CHIP_MODEL_FALLBACK)) {
    chipModel = WiFi.macAddress(); // placeholder, sera remplacé par ESP.getChipModel() si disponible
    // ESP.getChipModel() retourne un String sur ESP32
    String cm = ESP.getChipModel();
    if (cm.length() > 0) {
      chipModel = cm;
    }
    chipCores = ESP.getChipCores();
    chipRevision = ESP.getChipRevision();
  }
}

void printWiFiInfo() {
  Serial.println(F("--- Informations reseau ---"));
  Serial.print(F("Adresse IP   : ")); Serial.println(localIP);
  Serial.print(F("Passerelle   : ")); Serial.println(gatewayIP);
  Serial.print(F("Masque       : ")); Serial.println(subnetMask);
  Serial.print(F("Adresse MAC  : ")); Serial.println(macAddress);
  Serial.print(F("RSSI         : ")); Serial.print(rssi); Serial.println(F(" dBm"));
  Serial.print(F("Canal        : ")); Serial.println(wifiChannel);
  Serial.print(F("Temps connexion : ")); Serial.print(connectDurationMs); Serial.println(F(" ms"));
  Serial.print(F("Chip model   : ")); Serial.println(chipModel);
  Serial.print(F("Chip cores   : ")); Serial.println(chipCores);
  Serial.print(F("Chip revision: ")); Serial.println(chipRevision);
  Serial.println(F("--------------------------------"));
}

// =============================================================================
// Helpers JSON / texte
// =============================================================================

String escapeJSON(const String& s) {
  String out;
  out.reserve(s.length() + 8);
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    switch (c) {
      case '"':  out += F("\\\""); break;
      case '\\': out += F("\\\\"); break;
      case '\n': out += F("\\n"); break;
      case '\r': out += F("\\r"); break;
      case '\t': out += F("\\t"); break;
      case '\b': out += F("\\b"); break;
      case '\f': out += F("\\f"); break;
      default:
        if ((unsigned char)c < 0x20) {
          char buf[8];
          snprintf(buf, sizeof(buf), "\\u%04x", c);
          out += buf;
        } else {
          out += c;
        }
    }
  }
  return out;
}

String buildUptimeString(unsigned long ms) {
  unsigned long totalSec = ms / 1000UL;
  unsigned long days = totalSec / 86400UL;
  totalSec %= 86400UL;
  unsigned long hours = totalSec / 3600UL;
  totalSec %= 3600UL;
  unsigned long minutes = totalSec / 60UL;
  unsigned long seconds = totalSec % 60UL;

  char buf[32];
  if (days > 0) {
    snprintf(buf, sizeof(buf), "%lu j %02lu:%02lu:%02lu", days, hours, minutes, seconds);
  } else {
    snprintf(buf, sizeof(buf), "%02lu:%02lu:%02lu", hours, minutes, seconds);
  }
  return String(buf);
}

size_t freeHeap() {
  return ESP.getFreeHeap();
}

// Validation basique de syntaxe JSON (objet uniquement)
// Verifie : accolades equilibrees, chaînes correctement fermées,
// pas de caractères de contrôle non échappés dans les chaînes.
bool isValidJSON(const String& s) {
  String trimmed = s;
  trimmed.trim();
  if (trimmed.length() < 2) return false;
  if (trimmed[0] != '{' || trimmed[trimmed.length() - 1] != '}') return false;

  int braceDepth = 0;
  bool inString = false;
  bool escapeNext = false;

  for (size_t i = 0; i < trimmed.length(); i++) {
    char c = trimmed[i];

    if (escapeNext) {
      escapeNext = false;
      continue;
    }

    if (inString) {
      if (c == '\\') {
        escapeNext = true;
      } else if (c == '"') {
        inString = false;
      } else if ((unsigned char)c < 0x20) {
        return false;
      }
      continue;
    }

    if (c == '"') {
      inString = true;
    } else if (c == '{') {
      braceDepth++;
    } else if (c == '}') {
      braceDepth--;
      if (braceDepth < 0) return false;
    }
  }

  return (braceDepth == 0 && !inString);
}

// =============================================================================
// Handlers HTTP (avec comptage des requêtes)
// =============================================================================

void handleRoot() {
  requestCount++;
  server.sendHeader(F("Content-Type"), F("text/html; charset=utf-8"));
  server.send(200, F("text/html; charset=utf-8"), HTML_PAGE);
}

void handleHealth() {
  requestCount++;
  String ip = wifiConnected ? localIP : String(F("non connecte"));
  String statusStr = wifiConnected ? F("connected") : F("disconnected");
  String uptime = buildUptimeString(millis() - bootTime);

  String json = "{";
  json += F("\"status\":\"ok\",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += escapeJSON(ip); json += F("\",");
  json += F("\"uptime_ms\":"); json += (millis() - bootTime); json += F(",");
  json += F("\"uptime\":\""); json += escapeJSON(uptime); json += F("\",");
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\"");
  json += F("}");

  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(200, F("application/json"), json);
}

void handleStatus() {
  requestCount++;

  String ip = wifiConnected ? localIP : String(F("non connecte"));
  String statusStr = wifiConnected ? F("connected") : F("disconnected");
  String uptime = buildUptimeString(millis() - bootTime);

  String json = "{";
  json += F("\"device_id\":\""); json += escapeJSON(macAddress); json += F("\",");
  json += F("\"firmware\":\""); json += FIRMWARE_NAME; json += F(" ");
  json += FIRMWARE_VERSION; json += F("\",");
  json += F("\"chip\":\""); json += escapeJSON(chipModel); json += F("\",");
  json += F("\"chip_cores\":"); json += chipCores; json += F(",");
  json += F("\"chip_revision\":"); json += chipRevision; json += F(",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += escapeJSON(ip); json += F("\",");
  json += F("\"gateway\":\""); json += escapeJSON(gatewayIP); json += F("\",");
  json += F("\"subnet_mask\":\""); json += escapeJSON(subnetMask); json += F("\",");
  json += F("\"mac_address\":\""); json += escapeJSON(macAddress); json += F("\",");
  json += F("\"rssi\":"); json += rssi; json += F(",");
  json += F("\"wifi_channel\":"); json += wifiChannel; json += F(",");
  json += F("\"uptime_ms\":"); json += (millis() - bootTime); json += F(",");
  json += F("\"uptime\":\""); json += escapeJSON(uptime); json += F("\",");
  json += F("\"connect_time_ms\":"); json += connectDurationMs; json += F(",");
  json += F("\"free_heap\":"); json += freeHeap(); json += F(",");
  json += F("\"request_count\":"); json += requestCount; json += F(",");
  json += F("\"reconnect_count\":"); json += reconnectCount; json += F(",");
  json += F("\"reconnect_attempts\":"); json += reconnectAttempts;
  json += F("}");

  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(200, F("application/json"), json);
}

void handlePing() {
  requestCount++;
  String json = F("{\"ping\":\"ok\",\"timestamp_ms\":");
  json += millis();
  json += F("}");
  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(200, F("application/json"), json);
}

void handleEcho() {
  requestCount++;
  String body = server.arg("plain");
  if (body.length() == 0) {
    server.sendHeader(F("Content-Type"), F("application/json"));
    server.send(400, F("application/json"),
                  F("{\"error\":\"corps vide\"}"));
    return;
  }
  if (body.length() > MAX_JSON_BODY) {
    server.sendHeader(F("Content-Type"), F("application/json"));
    server.send(413, F("application/json"),
                  F("{\"error\":\"corps trop volumineux\"}"));
    return;
  }

  if (!isValidJSON(body)) {
    server.sendHeader(F("Content-Type"), F("application/json"));
    server.send(400, F("application/json"),
                  F("{\"error\":\"JSON invalide\"}"));
    return;
  }

  String json = F("{\"echo\":");
  json += body;
  json += F(",\"received_ms\":");
  json += millis();
  json += F("}");

  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(200, F("application/json"), json);
}

void handleTelemetry() {
  requestCount++;
  static unsigned int telemetryCounter = 0;
  telemetryCounter++;

  String ip = wifiConnected ? localIP : String(F("non connecte"));
  String statusStr = wifiConnected ? F("connected") : F("disconnected");
  String uptime = buildUptimeString(millis() - bootTime);

  String json = "{";
  json += F("\"telemetry\":\"ok\",");
  json += F("\"counter\":"); json += telemetryCounter; json += F(",");
  json += F("\"wifi_status\":\""); json += statusStr; json += F("\",");
  json += F("\"ip\":\""); json += escapeJSON(ip); json += F("\",");
  json += F("\"rssi\":"); json += rssi; json += F(",");
  json += F("\"wifi_channel\":"); json += wifiChannel; json += F(",");
  json += F("\"uptime_ms\":"); json += (millis() - bootTime); json += F(",");
  json += F("\"uptime\":\""); json += escapeJSON(uptime); json += F("\",");
  json += F("\"free_heap\":"); json += freeHeap(); json += F(",");
  json += F("\"simulated\":false");
  json += F("}");

  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(200, F("application/json"), json);
}

void handleNotFound() {
  requestCount++;
  String message = F("{\"error\":\"route introuvable\",\"path\":\"");
  jsonEscapeHelper(server.uri(), message);
  message += F("\"}");
  server.sendHeader(F("Content-Type"), F("application/json"));
  server.send(404, F("application/json"), message);
}

void jsonEscapeHelper(const String& s, String& out) {
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '"') out += F("\\\"");
    else if (c == '\\') out += F("\\\\");
    else if (c == '\n') out += F("\\n");
    else if (c == '\r') out += F("\\r");
    else if (c == '\t') out += F("\\t");
    else out += c;
  }
}

// =============================================================================
// Interface Web embarquee (HTML/CSS/JS inline, sans dependance externe)
// =============================================================================

const char HTML_PAGE[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MILES Wi-Fi Test</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #0a0a0a; color: #e0e0e0; }
  .container { max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
  header { display: flex; align-items: center; gap: 1rem; margin-bottom: 1.5rem; }
  h1 { font-size: 1.5rem; color: #00ffff; }
  .status { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #ff4444; }
  .status.connected { background: #00ff00; }
  .status.disconnected { background: #ff4444; }
  .status.error { background: #ffaa00; }
  .card { background: #161616; border: 1px solid #333; border-radius: 8px; padding: 1.25rem; margin-bottom: 1rem; }
  .card h2 { font-size: 1rem; color: #00ffff; margin-bottom: 0.75rem; border-bottom: 1px solid #333; padding-bottom: 0.4rem; }
  .row { display: flex; flex-wrap: wrap; gap: 1rem; }
  .col { flex: 1; min-width: 150px; }
  .label { font-size: 0.75rem; color: #888; text-transform: uppercase; letter-spacing: 0.05em; }
  .value { font-size: 1.1rem; font-weight: 600; margin-top: 0.25rem; font-family: monospace; }
  .value.ok { color: #00ff00; }
  .value.bad { color: #ff4444; }
  .section { margin-top: 2rem; }
  .section h3 { color: #00ffff; margin-bottom: 0.75rem; font-size: 1.1rem; }
  .btn { background: #00ffff; color: #000; border: none; padding: 0.6rem 1.2rem; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 0.9rem; }
  .btn:hover { background: #00e0e0; }
  .btn:disabled { background: #555; color: #999; cursor: not-allowed; }
  .input-group { display: flex; gap: 0.5rem; margin-bottom: 1rem; }
  input[type="text"] { flex: 1; background: #1a1a1a; border: 1px solid #444; color: #fff; padding: 0.6rem; border-radius: 6px; font-family: monospace; }
  #response { background: #0d0d0d; border: 1px solid #333; border-radius: 6px; padding: 1rem; font-family: monospace; font-size: 0.85rem; color: #00ff00; white-space: pre-wrap; max-height: 300px; overflow: auto; margin-top: 0.5rem; }
  .offline { color: #ff4444; }
  .online { color: #00ff00; }
  .rssi { font-family: monospace; }
</style>
</head>
<body>
  <div class="container">
    <header>
      <h1>MILES Wi-Fi Test</h1>
      <span class="status" id="statusLed"></span>
      <span id="statusText" class="value">Connexion...</span>
    </header>

    <div class="card">
      <h2>Connexion</h2>
      <div class="row">
        <div class="col">
          <div class="label">Statut Wi-Fi</div>
          <div class="value" id="wifiStatus">--</div>
        </div>
        <div class="col">
          <div class="label">Adresse IP</div>
          <div class="value" id="ipAddr">--</div>
        </div>
        <div class="col">
          <div class="label">Passerelle</div>
          <div class="value" id="gateway">--</div>
        </div>
        <div class="col">
          <div class="label">Masque</div>
          <div class="value" id="subnet_mask">--</div>
        </div>
      </div>
      <div class="row" style="margin-top: 0.75rem;">
        <div class="col">
          <div class="label">MAC</div>
          <div class="value" id="macAddr">--</div>
        </div>
        <div class="col">
          <div class="label">RSSI</div>
          <div class="value rssi" id="rssiVal">-- dBm</div>
        </div>
        <div class="col">
          <div class="label">Canal</div>
          <div class="value" id="channel">--</div>
        </div>
        <div class="col">
          <div class="label">Temps de connexion</div>
          <div class="value" id="connectTime">-- ms</div>
        </div>
      </div>
    </div>

    <div class="card">
      <h2>Systeme</h2>
      <div class="row">
        <div class="col">
          <div class="label">Firmware</div>
          <div class="value" id="firmware">MILES_WIFI_TEST 1.2.1</div>
        </div>
        <div class="col">
          <div class="label">Uptime</div>
          <div class="value" id="uptime">--</div>
        </div>
        <div class="col">
          <div class="label">RAM libre</div>
          <div class="value" id="freeHeap">-- bytes</div>
        </div>
        <div class="col">
          <div class="label">Requetes</div>
          <div class="value" id="reqCount">0</div>
        </div>
        <div class="col">
          <div class="label">Reconnexions</div>
          <div class="value" id="reconnectCount">0</div>
        </div>
      </div>
    </div>

    <div class="section">
      <h3>Test de communication</h3>
      <div class="input-group">
        <input type="text" id="echoInput" placeholder='Message JSON (ex: {"test":"ok"})' value='{"test":"hello"}'>
        <button class="btn" id="echoBtn">Envoyer</button>
      </div>
      <button class="btn" id="pingBtn">Test Ping (mesurer latence)</button>
      <div id="response"></div>
    </div>
  </div>

  <script>
    let offlineShown = false;

    function showResponse(text) {
      var el = document.getElementById('response');
      el.textContent = text;
    }

    async function fetchStatus() {
      try {
        var start = performance.now();
        var res = await fetch('/api/status', { cache: 'no-cache' });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        var end = performance.now();
        var data = await res.json();

        document.getElementById('statusLed').className = 'status connected';
        document.getElementById('statusText').textContent = 'Connecte';
        document.getElementById('statusText').className = 'value online';
        document.getElementById('wifiStatus').textContent = data.wifi_status || '--';

        document.getElementById('ipAddr').textContent = data.ip || '--';
        document.getElementById('gateway').textContent = data.gateway || '--';
        document.getElementById('subnet_mask').textContent = data.subnet_mask || '--';
        document.getElementById('macAddr').textContent = data.mac_address || '--';
        document.getElementById('rssiVal').textContent = (data.rssi !== undefined ? data.rssi + ' dBm' : '--');
        document.getElementById('channel').textContent = data.wifi_channel || '--';
        document.getElementById('connectTime').textContent = (data.connect_time_ms !== undefined ? data.connect_time_ms + ' ms' : '--');
        document.getElementById('uptime').textContent = data.uptime || '--';
        document.getElementById('freeHeap').textContent = (data.free_heap !== undefined ? data.free_heap + ' bytes' : '--');
        document.getElementById('reqCount').textContent = data.request_count !== undefined ? data.request_count : '0';
        document.getElementById('reconnectCount').textContent = data.reconnect_count !== undefined ? data.reconnect_count : '0';

        offlineShown = false;
      } catch (e) {
        document.getElementById('statusLed').className = 'status';
        document.getElementById('statusText').textContent = 'Inaccessible';
        document.getElementById('statusText').className = 'value offline';
        if (!offlineShown) {
          showResponse('ESP32 inaccessible : ' + e.message);
          offlineShown = true;
        }
      }
    }

    async function pingTest() {
      var btn = document.getElementById('pingBtn');
      btn.disabled = true;
      btn.textContent = 'Test en cours...';
      try {
        var start = performance.now();
        var res = await fetch('/api/ping', { cache: 'no-cache' });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        var end = performance.now();
        var data = await res.json();
        var rtt = Math.round(end - start);
        showResponse('Ping OK : ' + rtt + ' ms (navigateur <-> ESP32)\n' + JSON.stringify(data, null, 2));
      } catch (e) {
        showResponse('Erreur Ping : ' + e.message);
      }
      btn.disabled = false;
      btn.textContent = 'Test Ping (mesurer latence)';
    }

    async function echoTest() {
      var input = document.getElementById('echoInput').value.trim();
      var btn = document.getElementById('echoBtn');
      btn.disabled = true;
      btn.textContent = 'Envoi...';
      try {
        var start = performance.now();
        var res = await fetch('/api/echo', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: input
        });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        var end = performance.now();
        var text = await res.text();
        showResponse('Echo (' + Math.round(end - start) + ' ms) :\n' + text);
      } catch (e) {
        showResponse('Erreur Echo : ' + e.message);
      }
      btn.disabled = false;
      btn.textContent = 'Envoyer';
    }

    document.getElementById('pingBtn').addEventListener('click', pingTest);
    document.getElementById('echoBtn').addEventListener('click', echoTest);

    setInterval(fetchStatus, 2000);
    fetchStatus();
  </script>
</body>
</html>
)rawliteral";