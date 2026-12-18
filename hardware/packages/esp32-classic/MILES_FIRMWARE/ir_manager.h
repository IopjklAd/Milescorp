#pragma once
#include "hardware_config.h"
#include "sensor_types.h"
#include <esp32-hal-rmt.h>

// Local, single-use arm. No HTTP command and no automatic repeat.
class IrManager {
public:
  void begin();
  void update();
  void updateSinglePress(const ButtonReading& button);
  void updateVolumeTest(const ButtonReading& button, bool connected);
  Outputs status() const { return out; }

private:
  enum class Gesture { WaitRelease, Idle, Hold, Confirm, Tap, Spent };
  Gesture gesture = Gesture::WaitRelease;
  uint32_t gestureAt = 0;
  void pollTransmission(uint32_t now);
  Outputs out;
  rmt_data_t symbols[34] = {};
  uint32_t armedAt = 0, startedAt = 0, lineAt = 0;
  bool ready = false, discard = false;
  char line[16] = {};
  unsigned used = 0;
  void command(uint32_t now);
  void transmit(uint8_t address, uint8_t code, uint32_t now);
};
