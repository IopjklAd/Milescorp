#pragma once
#include "hardware_config.h"
#include "sensor_types.h"

class MotionManager {
public:
  void begin(bool fitted);
  void update();
  const MotionReading& lastReading() const { return sample; }

private:
  MotionReading sample;
  bool enabled = false, warming = false;
  int candidate = -1;
  uint32_t since = 0;
};
