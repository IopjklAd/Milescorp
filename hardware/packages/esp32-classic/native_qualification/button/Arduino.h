#pragma once
#include <cstdint>
#include <cstddef>
#include <string>
using String = std::string;
constexpr int LOW = 0;
constexpr int HIGH = 1;
constexpr int INPUT_PULLUP = 2;
extern uint32_t fakeTime;
extern int fakeGPIO;
inline unsigned long millis() { return fakeTime; }
inline int configuredPin=-1, configuredMode=-1, readPin=-1;
inline void pinMode(int pin, int mode) { configuredPin=pin; configuredMode=mode; }
inline int digitalRead(int pin) { readPin=pin; return fakeGPIO; }