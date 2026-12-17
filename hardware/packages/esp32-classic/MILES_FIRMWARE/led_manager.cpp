#include "led_manager.h"

void LedManager::begin() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  on = blink = false;
  lastToggle = millis();
}

void LedManager::update(bool connected, bool pressed, bool sending) {
  const uint32_t now = millis();
  if (now - lastToggle >= 500) {
    lastToggle = now;
    blink = !blink;
  }
  const bool next = sending || pressed || (!connected && blink);
  if (next != on) {
    on = next;
    digitalWrite(PIN_LED, on ? HIGH : LOW);
  }
}
