/*
 * MILES_FIRMWARE — Implémentation IrManager
 *
 * Émissions IR désactivées par défaut dans cette version.
 */

#include "ir_manager.h"

IrManager::IrManager()
  : _enabled(false)
  , _state(IR_STATE_DISABLED)
  , _activeUntilMs(0)
{
}

void IrManager::begin() {
  // Configurer GPIO4 pour LEDC (38 kHz) mais ne pas activer l'émission
  // ESP32 Core 4.0.0 : ledcAttach(channel, freq, resolution) combine setup + attach
  ledcAttach(PIN_IR, IR_FREQUENCY_HZ, IR_LEDC_RESOLUTION);
  ledcWrite(PIN_IR, 0);

  _state = IR_STATE_DISABLED;
  _enabled = false;
}

void IrManager::update() {
  unsigned long now = millis();

  if (_state == IR_STATE_ACTIVE && now >= _activeUntilMs) {
    ledcWrite(IR_LEDC_CHANNEL, 0);
    _state = IR_STATE_IDLE;
  }
}

void IrManager::setEnabled(bool enabled) {
  _enabled = enabled;
  if (enabled && _state == IR_STATE_DISABLED) {
    _state = IR_STATE_IDLE;
  } else if (!enabled) {
    _state = IR_STATE_DISABLED;
    ledcWrite(IR_LEDC_CHANNEL, 0);
  }
}

bool IrManager::sendNec(uint32_t address, uint32_t command, uint8_t repeats) {
  // Dans cette version, les émissions IR sont désactivées.
  // Retourner false sans rien faire.
  (void)address;
  (void)command;
  (void)repeats;
  return false;
}