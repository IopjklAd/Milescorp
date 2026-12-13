#pragma once
#include <Arduino.h>
#include <deque>
#include <vector>

class TwoWire {
 public:
  struct Transaction {
    uint8_t address;
    bool combined;
    std::vector<uint8_t> bytes;
  };
  std::vector<Transaction> sent;
  std::vector<size_t> requests;
  std::vector<uint8_t> buffered, rx;
  std::deque<uint8_t> pollValues;
  uint8_t status = 0;
  int failByte = -1;
  size_t reported = 0;

  bool begin(int, int) { return true; }
  bool setClock(uint32_t) { return true; }
  size_t setBufferSize(size_t capacity) { return capacity; }
  void beginTransmission(uint8_t address) {
    address_ = address;
    buffered.clear();
    writes_ = 0;
    combined_ = false;
  }
  size_t write(uint8_t value) {
    if (writes_++ == failByte) return 0;
    buffered.push_back(value);
    return 1;
  }
  size_t write(const uint8_t* data, size_t count) {
    size_t i = 0;
    for (; i < count && write(data[i]); ++i) {}
    return i;
  }
  void flush() { buffered.clear(); rx.clear(); offset_ = 0; }
  uint8_t endTransmission(bool stop = true) {
    if (stop) sent.push_back({address_, false, buffered});
    else combined_ = status == 0;
    return status;
  }
  size_t requestFrom(uint8_t address, size_t count) {
    requests.push_back(count);
    sent.push_back({address, combined_, buffered});
    offset_ = 0;
    if (!pollValues.empty()) {
      rx = {pollValues.front()};
      pollValues.pop_front();
    }
    return reported;
  }
  int available() { return static_cast<int>(rx.size() - offset_); }
  int read() { return available() ? rx[offset_++] : -1; }

 private:
  uint8_t address_ = 0;
  int writes_ = 0;
  size_t offset_ = 0;
  bool combined_ = false;
};
extern TwoWire Wire;
