#pragma once
#include <cstdint>
#include <cstddef>
struct rmt_data_t { uint32_t level0, duration0, level1, duration1; };
constexpr int RMT_TX_MODE = 1, RMT_MEM_NUM_BLOCKS_1 = 1;
inline bool initOk = true, sendOk = true, txDone = false;
inline unsigned writes = 0;
inline rmt_data_t* sent = nullptr;
inline bool rmtInit(int pin, int mode, int blocks, unsigned freq) {
  return initOk && pin == 4 && mode == 1 && blocks == 1 && freq == 1000000;
}
inline bool rmtSetEOT(int pin, int level) { return pin == 4 && level == 0; }
inline bool rmtSetCarrier(int pin, bool enabled, bool low, unsigned hz, float duty) {
  return pin == 4 && enabled && !low && hz == 38000 && duty == 0.33f;
}
inline bool rmtWriteAsync(int pin, rmt_data_t* data, size_t count) {
  ++writes;
  sent = data;
  return sendOk && count == 34 && pin == 4;
}
inline bool rmtTransmitCompleted(int pin) { return txDone && pin == 4; }
