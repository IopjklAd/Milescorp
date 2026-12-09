/*
 * MILES_FIRMWARE — Implémentation WifiManager
 */

#include "wifi_manager.h"

// Inclure la configuration Wi-Fi (exemple par défaut pour la compilation)
#ifndef MILES_USE_WIFI_CONFIG
#include "wifi_config.example.h"
#else
#include "wifi_config.h"
#endif

WifiManager::WifiManager()
  : _state(WIFI_STATE_INIT)
{
}

void WifiManager::begin() {
  WiFi.mode(WIFI_STA);
  _state = WIFI_STATE_CONNECTING;
  _connectStartTime = millis();
  _lastError = "demarrage";

  // Première tentative de connexion (non bloquante, le timeout est géré dans update)
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

void WifiManager::update() {
  unsigned long now = millis();

  if (WiFi.status() == WL_CONNECTED) {
    if (_state != WIFI_STATE_CONNECTED) {
      // Nouvelle connexion établie
      onConnected();
    }
    _info.connected = true;
    updateInfo();
  } else {
    if (_state == WIFI_STATE_CONNECTED) {
      // Déconnexion détectée
      onDisconnected();
    }
    _info.connected = false;

    // Reconnexion non bloquante
    if (elapsed_ms(_lastReconnectAttempt, now, RECONNECT_INTERVAL_MS)) {
      _lastReconnectAttempt = now;
      _lastError = "reconnexion en cours";
      _state = WIFI_STATE_CONNECTING;
      _connectStartTime = now;
      WiFi.reconnect();
      _counters.reconnectAttempts++;
    }
  }
}

void WifiManager::attemptConnect() {
  // Cette méthode est appelée une seule fois depuis begin().
  // Le reste est géré par update() de manière non bloquante.
}

void WifiManager::onConnected() {
  _state = WIFI_STATE_CONNECTED;
  _info.connected = true;
  _info.connectStartTime = _connectStartTime;

  // La première connexion n'est pas une reconnexion : ne compter que les reconnexions
  if (_info.everConnected) {
    _counters.reconnectCount++;
  }
  _info.everConnected = true;

  _lastError = "";
  updateInfo();
}

void WifiManager::onDisconnected() {
  _state = WIFI_STATE_DISCONNECTED;
  _info.connected = false;
  _lastError = "deconnecte";
}

void WifiManager::updateInfo() {
  if (WiFi.status() != WL_CONNECTED) return;

  _info.localIP     = WiFi.localIP().toString();
  _info.gatewayIP   = WiFi.gatewayIP().toString();
  _info.subnetMask  = WiFi.subnetMask().toString();
  _info.macAddress  = WiFi.macAddress();
  _info.rssi        = WiFi.RSSI();
  _info.channel     = WiFi.channel();

  // Mise à jour des infos chip (une seule fois)
  if (_info.chipModel.isEmpty() || _info.chipModel == "ESP32-S3") {
    String cm = ESP.getChipModel();
    if (cm.length() > 0) {
      _info.chipModel = cm;
    } else {
      _info.chipModel = "ESP32";
    }
    _info.chipCores    = ESP.getChipCores();
    _info.chipRevision = ESP.getChipRevision();
  }

  _info.connectDurationMs = millis() - _connectStartTime;
}

// (elapsed_ms dans hardware_config.h gère le débordement de millis())