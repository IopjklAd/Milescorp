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

// New process, all managers enabled. Exercise the same button with a quiet
// PIR, a high PIR independent of the LED, then motion during I2C loss.
int combined() {
  const char* labels[] = {"down1", "up1", "down2", "up2", "down3", "up3"};
  unsigned next = 0;
  txDone = true;
  for (unsigned long t = 0; t <= 75000; t += 50) {
    pirLevel = (t >= 65500 && t < 69500) || (t >= 71800 && t < 73000) ? HIGH : LOW;
    if (t == 71000) Wire.status = 2;
    if (t >= 61000) buttonLevel = (t - 61000) % 5000 < 2000 ? LOW : HIGH;
    const bool capture = t >= 61000 && ((t-61000)%5000 == 100 || (t-61000)%5000 == 2100);
    tick(t, capture ? labels[next++] : nullptr);
    if (t >= 61000) {
      const auto& d = buttonManager.diagnostics();
      if (d.rawLow != (buttonLevel == LOW)) return 7;
      if (ledLevel != buttonManager.lastReading().reading)
        return 8;
    }
  }
  const auto& d = buttonManager.diagnostics();
  if (next != 6 || d.rawEdges != 6 || d.presses != 3 || d.releases != 3 || writes != (MILES_SINGLE_PRESS ? 3 : 0)) return 9;
  return 0;
}

int main(int argc, char** argv) {
  Wire.reported = 1;
  Wire.rx = {1};
  setup();
  WiFi.connected = true;
  if (argc == 2 && std::string(argv[1]) == "--combined") return combined();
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
#if MILES_SINGLE_PRESS
  if (writes != 1 || !irManager.status().busy) return 11;
  txDone = true;
  tick(2200);
  txDone = false;
#endif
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
#if MILES_SINGLE_PRESS
  Serial.input = "ARM IR\nNEC 04 08\n";
  buttonLevel = HIGH;
  tick(49000); tick(49050);
  if (writes != 1 || irManager.status().armed) return 12;
  tick(59500); // Refresh the released sample before the next debounced edge.
  buttonLevel = LOW;
  tick(59960);
#elif MILES_VOLUME_TEST
  // A serial command must have no effect in the portable sketch.
  Serial.input = "ARM IR\nNEC 04 08\n";
  buttonLevel = HIGH;
  tick(49000); tick(49050);
  buttonLevel = LOW;
  tick(53500); tick(53550);
  buttonLevel = HIGH;
  tick(58500); tick(58550);
  if (!irManager.status().armed || writes) return 4;
  buttonLevel = LOW;
  tick(59500); tick(59550);
  if (!irManager.status().armed || writes) return 5;
#endif
  tick(59999, "warming");
  tick(60000);
  tick(60030, "rest");
  pirLevel = HIGH;
  tick(60031);
  pirLevel = LOW;
  tick(60040, "glitch");
  pirLevel = HIGH;
  buttonLevel = HIGH;
  tick(60050);
  Serial.input = "ARM IR\nNEC 01 02\n";
  tick(60080, "movement");
  tick(60100, "during_tx");
  const unsigned expected = MILES_SINGLE_PRESS ? 2 : 1;
  if (writes != expected || !irManager.status().busy || ledLevel != HIGH) return 1;
#if MILES_VOLUME_TEST
  for (int i=0; i<32; ++i)
    if (sent[i+1].duration1 != ((0xFD02FB04u >> i & 1) ? 1690u : 560u)) return 6;
#endif
  txDone = true;
  tick(60160, "tx_complete");
  if (irManager.status().completed != expected) return 2;
  // Motion stays active after TX. Only the button or TX can light the online LED.
  if (!motionManager.lastReading().reading || ledLevel != LOW || ledManager.isOn()) return 10;
  tick(62080, "periodic");
  pirLevel = LOW;
  tick(62081);
  tick(62111, "quiet");
  if (ledLevel != LOW) return 3;
  auto& network = *WebServer::active;
  network.path = "/api/telemetry";
  network.status = 0;
  loop();
  std::cout << "diagnostics\t" << network.status << "\t0\t0\t" << network.response.value << '\n';
  network.path = "/api/actuators";
  network.status = 0;
  loop();
  std::cout << "outputs\t" << network.status << "\t0\t0\t" << network.response.value << '\n';
}
