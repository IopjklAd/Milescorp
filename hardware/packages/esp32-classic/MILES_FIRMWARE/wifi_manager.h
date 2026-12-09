/*
 * MILES_FIRMWARE — Gestionnaire Wi-Fi
 * ===================================
 *
 * Gère la connexion Wi-Fi de manière non bloquante avec reconnexion automatique.
 * Aucune donnée confidentielle n'est incluse dans ce fichier.
 */

#ifndef MILES_WIFI_MANAGER_H
#define MILES_WIFI_MANAGER_H

#include <Arduino.h>
#include <WiFi.h>
#include "hardware_config.h"

// ---------------------------------------------------------------------------
// États Wi-Fi
// ---------------------------------------------------------------------------
enum WifiState {
  WIFI_STATE_INIT,        // Initialisation, pas encore tenté
  WIFI_STATE_CONNECTING,  // Connexion en cours
  WIFI_STATE_CONNECTED,   // Connecté au point d'accès
  WIFI_STATE_DISCONNECTED // Déconnecté, reconnexion en attente
};

// ---------------------------------------------------------------------------
// Informations réseau
// ---------------------------------------------------------------------------
struct WifiInfo {
  bool      connected   = false;
  bool      everConnected = false;
  String    localIP;
  String    gatewayIP;
  String    subnetMask;
  String    macAddress;
  int       rssi        = 0;
  int       channel     = 0;
  String    chipModel;
  int       chipCores   = 0;
  int       chipRevision= 0;
  unsigned long connectDurationMs = 0;
  unsigned long connectStartTime  = 0;
};

// ---------------------------------------------------------------------------
// Compteurs de reconnexion
// ---------------------------------------------------------------------------
struct WifiCounters {
  unsigned int reconnectAttempts = 0;  // tentatives lancées
  unsigned int reconnectCount    = 0;  // reconnexions réellement réussies
};

// ---------------------------------------------------------------------------
// Classe WifiManager
// ---------------------------------------------------------------------------
class WifiManager {
public:
  WifiManager();

  // Initialisation (appelée depuis setup)
  void begin();

  // Traitement non bloquant (appelée depuis loop)
  void update();

  // État courant
  WifiState state() const { return _state; }
  bool isConnected() const { return _info.connected; }

  // Informations réseau
  const WifiInfo& info() const { return _info; }

  // Compteurs
  const WifiCounters& counters() const { return _counters; }

  // Dernière erreur de connexion (texte)
  const String& lastError() const { return _lastError; }

private:
  WifiState _state;
  WifiInfo  _info;
  WifiCounters _counters;
  String    _lastError;

  unsigned long _lastReconnectAttempt = 0;
  unsigned long _connectStartTime     = 0;

  void attemptConnect();
  void updateInfo();
  void onConnected();
  void onDisconnected();
};

#endif // MILES_WIFI_MANAGER_H