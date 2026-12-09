/*
 * MILES_FIRMWARE — Implémentation ButtonManager
 */

#include "button_manager.h"

ButtonManager::ButtonManager()
  : _sequence(0)
  , _rawPressed(false)
  , _stablePressed(false)
  , _lastChangeMs(0)
{
  _lastReading.available = false;
  _lastReading.valid = false;
  _lastReading.reading = 0;
}

bool ButtonManager::readRaw() const {
  // INPUT_PULLUP : HIGH = relâché, LOW = appuyé
  return (digitalRead(PIN_BUTTON) == LOW);
}

void ButtonManager::begin() {
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  delay(10); // Laisser le pull-up se stabiliser

  _rawPressed = readRaw();
  _stablePressed = _rawPressed;
  _lastChangeMs = millis();
  _sequence = 0;

  _lastReading.available = true;
  _lastReading.valid = true;
  _lastReading.reading = _stablePressed ? 1 : 0;
  _lastReading.sequence = _sequence;
  _lastReading.sampled_at_ms = millis();
  _lastReading.error = "";
}

void ButtonManager::update() {
  unsigned long now = millis();
  bool raw = readRaw();

  // Détection de changement d'état brut
  if (raw != _rawPressed) {
    _rawPressed = raw;
    _lastChangeMs = now;
  }

  // Anti-rebond : attendre DEBOUNCE_MS avant d'accepter le nouvel état stable
  if ((now - _lastChangeMs) >= BUTTON_DEBOUNCE_MS && raw != _stablePressed) {
    _stablePressed = raw;
    _sequence++;

    _lastReading.available = true;
    _lastReading.valid = true;
    _lastReading.reading = _stablePressed ? 1 : 0;
    _lastReading.sequence = _sequence;
    _lastReading.sampled_at_ms = now;
    _lastReading.error = "";
  } else if (_sequence == 0) {
      // Première lecture initiale déjà faite dans begin()
  }
}