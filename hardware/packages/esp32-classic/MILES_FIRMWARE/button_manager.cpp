#include "button_manager.h"

ButtonManager::ButtonManager()
  : _sequence(0),
    _rawPressed(false),
    _stablePressed(false),
    _lastChangeMs(0)
{
}

bool ButtonManager::readRaw() const {
  return digitalRead(PIN_BUTTON) == LOW;
}

void ButtonManager::begin() {
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  _lastReading = ButtonReading{};
  _lastReading.error = "initializing";
  _sequence = 0;
  _rawPressed = readRaw();
  _stablePressed = _rawPressed;
  _lastChangeMs = millis();
  _diag = ButtonDiagnostics{};
  _diag.samples = 1;
  _diag.sampledAt = _lastChangeMs;
  _diag.rawLow = _rawPressed;
}

void ButtonManager::update() {
  const unsigned long now = millis();
  const bool raw = readRaw();

  const uint32_t gap = uint32_t(now) - _diag.sampledAt;
  if (gap > _diag.maxGap) _diag.maxGap = gap;
  _diag.sampledAt = now;
  ++_diag.samples;
  _diag.rawLow = raw;
  if (raw != _rawPressed) {
    ++_diag.rawEdges;
    _rawPressed = raw;
    _lastChangeMs = now;
  }

  if (!elapsed_ms(_lastChangeMs, now, BUTTON_DEBOUNCE_MS)) {
    return;
  }

  const bool first = !_lastReading.available;
  const bool changed = raw != _stablePressed;
  const bool periodic = elapsed_ms(
      _lastReading.sampled_at_ms, now, BUTTON_PERIOD_MS);

  if (!first && !changed && !periodic) {
    return;
  }

  if (changed) {
    if (raw) ++_diag.presses;
    else ++_diag.releases;
  }
  _stablePressed = raw;
  _lastReading.available = true;
  _lastReading.valid = true;
  _lastReading.reading = raw ? 1 : 0;
  _lastReading.sequence = ++_sequence;
  _lastReading.sampled_at_ms = now;
  _lastReading.error = "";
}
