#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
extern uint32_t fakeTime;
inline unsigned long millis() { return fakeTime; }
inline unsigned long micros() { return fakeTime*1000u; }
inline void delay(unsigned long n) { fakeTime+=n; }
inline void delayMicroseconds(unsigned long n) { fakeTime+=n/1000; }