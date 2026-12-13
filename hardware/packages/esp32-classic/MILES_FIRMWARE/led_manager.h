#pragma once
#include "hardware_config.h"

class LedManager {
public:
  void begin();
  void update(bool connected, bool motion, bool pressed, bool sending);
  bool isOn() const { return on; }
private:
  bool on = false;
  uint32_t lastToggle = 0;
  bool blink = false;
};
