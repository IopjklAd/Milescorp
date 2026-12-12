#pragma once
#include "Arduino.h"
constexpr int WIFI_STA = 1;
constexpr int WL_CONNECTED = 3;
struct FakeIP {
  const char* text;
  String toString() const { return text; }
};
inline struct WifiDouble {
  bool connected = false;
  void mode(int) {}
  void begin(const char*, const char*) {}
  void reconnect() {}
  int status() const { return connected ? WL_CONNECTED : 0; }
  FakeIP localIP() const { return {"192.0.2.15"}; }
  FakeIP gatewayIP() const { return {"192.0.2.1"}; }
  FakeIP subnetMask() const { return {"255.255.255.0"}; }
  String macAddress() const { return "02:00:00:00:00:01"; }
  int RSSI() const { return -57; }
  int channel() const { return 6; }
} WiFi;
