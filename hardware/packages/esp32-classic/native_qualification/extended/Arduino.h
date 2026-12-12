#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
extern uint32_t fakeTime;
extern uint32_t fakeMicros;
inline unsigned long millis() { return fakeTime; }
inline unsigned long micros() { return fakeMicros; }
inline void delay(unsigned long n) { fakeTime += n; fakeMicros += n * 1000u; }
inline void delayMicroseconds(unsigned long n) { fakeMicros += n; }
