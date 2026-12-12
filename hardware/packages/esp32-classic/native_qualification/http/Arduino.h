#pragma once
#include <cstdint>
#include <cstdio>
#include <string>
#include <type_traits>
#define F(s) (s)
constexpr int HEX = 16;
extern unsigned long clockMs;
inline unsigned long millis() { return clockMs; }

class String {
 public:
  std::string value;
  String() = default;
  String(const char* s) : value(s) {}
  String(const std::string& s) : value(s) {}
  template <typename T, typename = std::enable_if_t<std::is_integral_v<T>>>
  String(T n, int base = 10) {
    if (base == HEX) {
      char buffer[17];
      std::snprintf(buffer, sizeof buffer, "%llx", static_cast<unsigned long long>(n));
      value = buffer;
    } else value = std::to_string(n);
  }
  template <typename T, typename = std::enable_if_t<std::is_integral_v<T>>>
  String& operator+=(T n) { return *this += String(n); }
  String& operator+=(char c) { value += c; return *this; }
  String& operator+=(const String& s) { value += s.value; return *this; }
  friend String operator+(String a, const String& b) { return a += b; }
  bool operator==(const String& s) const { return value == s.value; }
  char operator[](size_t i) const { return value[i]; }
  size_t length() const { return value.size(); }
  bool isEmpty() const { return value.empty(); }
  void reserve(size_t n) { value.reserve(n); }
  void trim() {
    auto first = value.find_first_not_of(" \t\r\n\v\f");
    if (first == std::string::npos) value.clear();
    else value = value.substr(first, value.find_last_not_of(" \t\r\n\v\f") - first + 1);
  }
};
inline struct EspDouble {
  uint32_t getFreeHeap() const { return 123456; }
  const char* getChipModel() const { return "ESP32"; }
  int getChipCores() const { return 2; }
  int getChipRevision() const { return 3; }
} ESP;

extern int buttonLevel;
constexpr int LOW = 0, HIGH = 1, INPUT_PULLUP = 2, OUTPUT = 3;
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline int digitalRead(int) { return buttonLevel; }
inline unsigned long micros() { return clockMs * 1000UL; }
inline void delay(unsigned long ms) { clockMs += ms; }
inline void delayMicroseconds(unsigned long us) { clockMs += us / 1000UL; }
inline struct SerialDouble {
  void begin(int) {}
  explicit operator bool() const { return true; }
  template <typename... Args> void print(Args&&...) {}
  template <typename... Args> void println(Args&&...) {}
} Serial;
