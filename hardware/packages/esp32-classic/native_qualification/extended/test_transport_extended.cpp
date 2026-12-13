#include "PWFusion_VL53L3C.h"
#include "vl53lx_platform.h"
#include <algorithm>
#include <array>
#include <iostream>

uint32_t fakeTime;
uint32_t fakeMicros;
TwoWire Wire;
enum Call { RESET, BOOT, INIT, START, STOP, REARM, READY, MEASURE, MODE, BUDGET, TUNING };
std::vector<Call> calls;
Call failure = RESET;
VL53LX_Error injected = VL53LX_ERROR_NONE;
uint8_t rawReady;
VL53LX_MultiRangingData_t sample{};
VL53LX_DistanceModes mode;
uint32_t budget;
uint16_t tuningId;
int32_t tuningValue;
VL53LX_Dev_t* lastDevice;

VL53LX_Error record(VL53LX_Dev_t* dev, Call call) {
  lastDevice = dev;
  calls.push_back(call);
  return call == failure ? injected : VL53LX_ERROR_NONE;
}
VL53LX_Error VL53LX_software_reset(VL53LX_Dev_t* d) { return record(d, RESET); }
VL53LX_Error VL53LX_WaitDeviceBooted(VL53LX_Dev_t* d) { return record(d, BOOT); }
VL53LX_Error VL53LX_DataInit(VL53LX_Dev_t* d) { return record(d, INIT); }
VL53LX_Error VL53LX_StartMeasurement(VL53LX_Dev_t* d) { return record(d, START); }
VL53LX_Error VL53LX_StopMeasurement(VL53LX_Dev_t* d) { return record(d, STOP); }
VL53LX_Error VL53LX_ClearInterruptAndStartMeasurement(VL53LX_Dev_t* d) { return record(d, REARM); }
VL53LX_Error VL53LX_GetMeasurementDataReady(VL53LX_Dev_t* d, uint8_t* r) {
  *r = rawReady;
  return record(d, READY);
}
VL53LX_Error VL53LX_GetMultiRangingData(VL53LX_Dev_t* d, VL53LX_MultiRangingData_t* r) {
  *r = sample;
  return record(d, MEASURE);
}
VL53LX_Error VL53LX_SetDistanceMode(VL53LX_Dev_t* d, VL53LX_DistanceModes value) {
  mode = value;
  return record(d, MODE);
}
VL53LX_Error VL53LX_SetMeasurementTimingBudgetMicroSeconds(VL53LX_Dev_t* d, uint32_t usec) {
  budget = usec;
  return record(d, BUDGET);
}
VL53LX_Error VL53LX_SetTuningParameter(VL53LX_Dev_t* d, uint16_t id, int32_t value) {
  tuningId = id;
  tuningValue = value;
  return record(d, TUNING);
}

int passed, failed;
void check(bool ok, const char* name) {
  std::cout << (ok ? "PASS " : "FAIL ") << name << '\n';
  ok ? ++passed : ++failed;
}

int main() {
  VL53L3C sensor{};
  uint8_t marker = 0xA5;
  check(sensor.read(0, &marker, 1) && sensor.write(0, &marker, 1), "raw I2C before begin");
  check(sensor.startMeasurement() == VL53LX_ERROR_CONTROL_INTERFACE && calls.empty(), "start before begin avoids ST");
  for (auto step : {RESET, BOOT, INIT}) {
    calls.clear();
    failure = step;
    injected = VL53LX_ERROR_TIME_OUT;
    std::vector<Call> sequence{RESET, BOOT, INIT};
    sequence.resize(static_cast<size_t>(step) + 1);
    check(sensor.beginChecked(Wire) == injected && calls == sequence, "initialization stops after failing stage");
    const auto requests = Wire.requests.size();
    check(sensor.read(0, &marker, 1) && Wire.requests.size() == requests, "failed begin detaches raw bus");
  }
  injected = VL53LX_ERROR_NONE;
  calls.clear();
  check(sensor.beginChecked(Wire) == 0 && calls == std::vector<Call>{RESET, BOOT, INIT}
        && lastDevice->pParent == &sensor, "initialization order and parent");
  using Operation = VL53LX_Error (VL53L3C::*)();
  for (auto item : {std::pair<Call, Operation>{START, &VL53L3C::startMeasurement},
                    {STOP, &VL53L3C::stopMeasurement}, {REARM, &VL53L3C::startNextMeasurement}}) {
    calls.clear();
    check((sensor.*item.second)() == 0 && calls == std::vector<Call>{item.first}, "operation forwarded once");
    failure = item.first;
    injected = VL53LX_ERROR_TIME_OUT;
    check((sensor.*item.second)() == injected && calls.size() == 2, "operation error forwarded");
    injected = VL53LX_ERROR_NONE;
  }
  bool ready = true;
  rawReady = 0;
  check(sensor.dataIsReadyChecked(ready) == 0 && !ready, "not ready without error");
  rawReady = 1;
  check(sensor.dataIsReadyChecked(ready) == 0 && ready && sensor.dataIsReady(), "ready");
  failure = READY; injected = VL53LX_ERROR_TIME_OUT;
  check(sensor.dataIsReadyChecked(ready) == injected && !ready && !sensor.dataIsReady(), "ready output cleared on error");
  injected = VL53LX_ERROR_NONE;
  calls.clear();
  check(sensor.getMeasurmentData(nullptr) == VL53LX_ERROR_INVALID_PARAMS && calls.empty(), "null result rejected");
  MeasurmentResult result{};
  check(sensor.getMeasurmentData(&result) == 0 && result.numObjs == 0, "zero targets");
  for (size_t i = 0; i < VL53LX_MAX_RANGE_RESULTS; ++i) {
    auto& target = sample.RangeData[i];
    target.RangeMilliMeter = 120 + i;
    target.RangeMinMilliMeter = 100;
    target.RangeMaxMilliMeter = 200;
    target.RangeStatus = i;
    target.SigmaMilliMeter = 32768;
    target.SignalRateRtnMegaCps = 98304;
    target.AmbientRateRtnMegaCps = 131072;
  }
  for (auto count : {1, VL53LX_MAX_RANGE_RESULTS}) {
    sample.NumberOfObjectsFound = count;
    check(sensor.getMeasurmentData(&result) == 0 && result.numObjs == count, "target count");
    for (int i = 0; i < count; ++i) {
      auto target = result.rangeData[i];
      check(target.Range == 120 + i && target.RangeMin == 100 && target.RangeMax == 200
            && target.RangeStatus == i && target.Sigma == 0.5f && target.SignalRate == 1.5f
            && target.AmbientRate == 2.0f, "target conversions");
    }
  }
  sample.NumberOfObjectsFound = VL53LX_MAX_RANGE_RESULTS + 1;
  check(sensor.getMeasurmentData(&result) == VL53LX_ERROR_INVALID_PARAMS && result.numObjs == 0
        && result.rangeData[0].Range == 120, "excess count clears count and preserves slots");
  sample.NumberOfObjectsFound = 0;
  failure = MEASURE; injected = VL53LX_ERROR_TIME_OUT;
  check(sensor.getMeasurmentData(&result) == injected && result.numObjs == 0
        && result.rangeData[0].Range == 120, "measure error clears count and preserves slots");
  injected = VL53LX_ERROR_NONE;
  check(sensor.setDistanceMode(DIST_SHORT) == 0 && mode == VL53LX_DISTANCEMODE_SHORT, "short mode");
  check(sensor.setDistanceMode(DIST_MEDIUM) == 0 && mode == VL53LX_DISTANCEMODE_MEDIUM, "medium mode");
  check(sensor.setDistanceMode(DIST_LONG) == 0 && mode == VL53LX_DISTANCEMODE_LONG, "long mode");
  failure = MODE; injected = VL53LX_ERROR_INVALID_PARAMS;
  check(sensor.setDistanceMode(DIST_LONG) == injected, "mode error");
  failure = BUDGET;
  check(sensor.setTimingBudget(0) == injected && budget == 0, "provider validates budget");
  failure = TUNING;
  check(sensor.setTuningParameter(11, -3) == injected && tuningId == 11 && tuningValue == -3, "tuning forwarding and error");

  uint16_t reg = 0x1234;
  std::array<uint8_t, 257> dest;
  dest.fill(0xA5);
  std::array<uint8_t, 255> payload{};
  check(!sensor.write(reg, nullptr, 0) && Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34}, "zero write sends register");
  auto count = Wire.sent.size();
  check(sensor.write(reg, payload.data(), 255) && sensor.write(reg, nullptr, 1) &&
        !sensor.read(reg, nullptr, 0) && Wire.sent.size() == count, "length guards avoid I2C");
  check(!sensor.write(reg, payload.data(), 254) && Wire.sent.back().bytes.size() == 256, "254-byte write");
  Wire.rx.assign(256, 0xFE);
  Wire.reported = 256;
  check(!sensor.read(reg, dest.data(), 256) && Wire.requests.back() == 256
        && Wire.sent.back().combined && Wire.sent.back().address == 0x29
        && Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34}
        && std::all_of(dest.begin(), dest.end() - 1, [](uint8_t b) { return b == 0xFE; })
        && dest.back() == 0xA5, "256-byte read and repeated start");
  for (int byte : {0, 1}) {
    Wire.failByte = byte;
    count = Wire.requests.size();
    marker = 0xA5;
    check(sensor.read(reg, &marker, 1) && Wire.requests.size() == count
          && !Wire.sent.back().combined && Wire.sent.back().bytes.empty() && marker == 0xA5,
          "failed register index releases transaction without prefix or read");
  }
  for (int byte : {0, 1, 2, 3, 5, 255}) {
    Wire.failByte = byte;
    count = Wire.sent.size();
    check(sensor.write(reg, payload.data(), byte == 255 ? 254 : 4)
          && Wire.sent.size() == count + 1 && !Wire.sent.back().combined
          && Wire.sent.back().bytes.empty(), "short write releases transaction without prefix");
    Wire.failByte = -1;
    check(!sensor.write(reg, payload.data(), 1)
          && Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34, 0},
          "next write is independent after discard");
  }
  Wire.status = 4;
  count = Wire.requests.size();
  check(sensor.read(reg, &marker, 1) && Wire.requests.size() == count && marker == 0xA5, "endTransmission read error");
  check(sensor.write(reg, &marker, 1), "endTransmission write error");
  Wire.status = 0;
  dest.fill(0xA5);
  for (size_t reported : {0u, 1u, 3u}) {
    Wire.reported = reported;
    Wire.rx = {0, 1};
    check(sensor.read(reg, dest.data(), 2) && dest[0] == 0xA5 && dest[1] == 0xA5, "inconsistent count preserves destination");
  }
  Wire.reported = 2;
  Wire.rx = {0};
  check(sensor.read(reg, dest.data(), 2) && dest[0] == 0xA5 && dest[1] == 0xA5, "EOF preserves destination");
  VL53LX_Dev_t noParent{};
  check(VL53LX_WriteMulti(&noParent, reg, payload.data(), 1) == VL53LX_ERROR_CONTROL_INTERFACE
        && VL53LX_WriteMulti(nullptr, reg, payload.data(), 1) == VL53LX_ERROR_CONTROL_INTERFACE,
        "ST write guards");
  check(VL53LX_WrByte(lastDevice, reg, 0x98) == 0 &&
        Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34, 0x98}, "WrByte");
  check(VL53LX_WrWord(lastDevice, reg, 0x9876) == 0 &&
        Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34, 0x98, 0x76}, "WrWord");
  check(VL53LX_WrDWord(lastDevice, reg, 0x98765432) == 0 &&
        Wire.sent.back().bytes == std::vector<uint8_t>{0x12, 0x34, 0x98, 0x76, 0x54, 0x32}, "WrDWord");

  uint32_t tick;
  int32_t clock;
  fakeTime = UINT32_MAX;
  check(VL53LX_GetTickCount(&tick) == 0 && tick == UINT32_MAX &&
        VL53LX_GetTickCount(nullptr) == VL53LX_ERROR_INVALID_PARAMS, "tick at wrap boundary");
  fakeMicros = 0x80000000u;
  check(VL53LX_GetTimerValue(&clock) == 0 && clock == INT32_MIN, "timer bit pattern across sign boundary");
  check(VL53LX_GetTimerFrequency(&clock) == 0 && clock == 1000000, "timer frequency");
  check(VL53LX_WaitUs(lastDevice, -1) == VL53LX_ERROR_INVALID_PARAMS && fakeMicros == 0x80000000u, "negative microsecond wait");
  check(VL53LX_WaitMs(lastDevice, -1) == VL53LX_ERROR_INVALID_PARAMS && fakeTime == UINT32_MAX, "negative millisecond wait");
  fakeTime = UINT32_MAX;
  fakeMicros = UINT32_MAX;
  check(VL53LX_WaitMs(lastDevice, 2) == 0 && fakeTime == 1 &&
        VL53LX_WaitUs(lastDevice, 2) == 0 && fakeMicros == 2001, "positive delay and clock wrap");
  Wire.reported = 1;
  Wire.rx = {0xC2};
  check(VL53LX_WaitValueMaskEx(lastDevice, 0, reg, 2, 3, 5) == 0, "matching poll at zero timeout");
  fakeTime = UINT32_MAX - 1;
  Wire.pollValues = {0, 0, 2};
  check(VL53LX_WaitValueMaskEx(lastDevice, 5, reg, 2, 3, 0) == 0 && fakeTime == 0, "poll progression with zero interval and wrap");
  Wire.rx = {0};
  fakeTime = UINT32_MAX - 1;
  check(VL53LX_WaitValueMaskEx(lastDevice, 5, reg, 2, 3, 10) == VL53LX_ERROR_TIME_OUT
        && fakeTime == 3, "timeout clips interval across wrap");
  Wire.reported = 0;
  check(VL53LX_WaitValueMaskEx(lastDevice, 5, reg, 2, 3, 1) == VL53LX_ERROR_CONTROL_INTERFACE
        && fakeTime == 3, "poll preserves bus error");
  if (failed == 0) {
    check(VL53LX_GetTimerValue(nullptr) == VL53LX_ERROR_INVALID_PARAMS &&
          VL53LX_GetTimerFrequency(nullptr) == VL53LX_ERROR_INVALID_PARAMS, "timer null guards");
  }
  std::cout << "PASSED: " << passed << "\nFAILED: " << failed << '\n';
  return failed != 0;
}
