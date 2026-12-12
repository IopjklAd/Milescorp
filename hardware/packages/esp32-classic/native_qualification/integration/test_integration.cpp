#include "MILES_FIRMWARE.ino"
#include "vl53lx_platform.h"
#include <iostream>

static_assert(sizeof(unsigned long) == 4, "This firmware uses a 32-bit millis clock");
unsigned long clockMs;
int buttonLevel = HIGH;
TwoWire Wire;
int measurements = 0;
int resets = 0;
int16_t distanceMm = 315;

// Stub only the actuator entry points used by the sketch.
IrManager::IrManager() = default;
void IrManager::begin() {}
void IrManager::update() {}
LedManager::LedManager() = default;
void LedManager::begin() {}
void LedManager::update() {}

VL53LX_Error VL53LX_software_reset(VL53LX_Dev_t* dev) {
  ++resets;
  return VL53LX_WrByte(dev, 0x1234, 1);
}
VL53LX_Error VL53LX_WaitDeviceBooted(VL53LX_Dev_t*) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_DataInit(VL53LX_Dev_t*) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_StartMeasurement(VL53LX_Dev_t*) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_StopMeasurement(VL53LX_Dev_t*) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_ClearInterruptAndStartMeasurement(VL53LX_Dev_t*) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_GetMeasurementDataReady(VL53LX_Dev_t* dev, uint8_t* result) {
  return VL53LX_RdByte(dev, 0x1235, result);
}
VL53LX_Error VL53LX_GetMultiRangingData(VL53LX_Dev_t*, VL53LX_MultiRangingData_t* result) {
  ++measurements;
  result->NumberOfObjectsFound = 1;
  result->RangeData[0].RangeMilliMeter = distanceMm;
  result->RangeData[0].RangeStatus = 0;
  return VL53LX_ERROR_NONE;
}
VL53LX_Error VL53LX_SetDistanceMode(VL53LX_Dev_t*, VL53LX_DistanceModes) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_SetMeasurementTimingBudgetMicroSeconds(VL53LX_Dev_t*, uint32_t) { return VL53LX_ERROR_NONE; }
VL53LX_Error VL53LX_SetTuningParameter(VL53LX_Dev_t*, uint16_t, int32_t) { return VL53LX_ERROR_NONE; }

void tick(unsigned long now, const char* label = nullptr) {
  clockMs = now;
  auto& network = *WebServer::active;
  network.method = HTTP_GET;
  network.path = "/api/sensors";
  network.status = 0;
  loop();
  if (label)
    std::cout << label << '\t' << network.status << '\t' << resets << '\t'
              << measurements << '\t' << network.response.value << '\n';
}

int main() {
  Wire.reported = 1;
  Wire.rx = {1};
  setup();
  WiFi.connected = true;
  tick(0, "startup");
  tick(50, "button_first");
  tick(100);
  tick(200);
  tick(201);
  tick(202, "distance_first");
  tick(203);
  Wire.reported = 0;
  Wire.status = 2;
  tick(204, "lost");
  tick(2049, "button_cached");
  tick(2050, "button_periodic");
  buttonLevel = LOW;
  tick(2051);
  tick(2100, "button_debouncing");
  tick(2101, "button_pressed");
  Wire.reported = 1;
  Wire.rx = {1};
  Wire.status = 0;
  tick(10203, "before_retry");
  tick(10204, "retry_reset");
  tick(10304);
  tick(10404);
  tick(10405);
  distanceMm = 486;
  tick(10406, "recovered");
}
