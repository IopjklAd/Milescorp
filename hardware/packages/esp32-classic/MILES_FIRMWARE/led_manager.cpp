/*
 * MILES_FIRMWARE — Implémentation LedManager
 */

#include "led_manager.h"

LedManager::LedManager()
  : _on(false)
  , _offAtMs(0)
  , _autoOff(false)
{
}

void LedManager::begin() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  _on = false;
}

void LedManager::update() {
  if (_autoOff && _on && millis() >= _offAtMs) {
    digitalWrite(PIN_LED, LOW);
    _on = false;
    _autoOff = false;
  }
}

void LedManager::setOn(bool on) {
  _on = on;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
  if (on && !_autoOff) {
    // Auto-extinction après 2 secondes (optionnel)
    _offAtMs = millis() + 2000;
    _autoOff = true;
  } else if (!on) {
    _autoOff = false;
  }
}