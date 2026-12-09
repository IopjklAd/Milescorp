/*
 * MILES_FIRMWARE — Gestionnaire de LED optionnelle
 * ================================================
 *
 * GPIO13 avec résistance 330 ohms en série.
 * La LED est optionnelle et peut ne pas être câblée.
 */

#ifndef MILES_LED_MANAGER_H
#define MILES_LED_MANAGER_H

#include <Arduino.h>
#include "hardware_config.h"

class LedManager {
public:
  LedManager();

  void begin();
  void update();

  void setOn(bool on);
  bool isOn() const { return _on; }

private:
  bool _on;
  unsigned long _offAtMs;
  bool _autoOff;
};

#endif // MILES_LED_MANAGER_H