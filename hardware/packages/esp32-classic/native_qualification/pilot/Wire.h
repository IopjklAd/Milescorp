#pragma once
#include "Arduino.h"
extern bool busPresent;
class TwoWire {
public:
 void beginTransmission(uint8_t) {}
 uint8_t endTransmission() { return busPresent ? 0 : 2; }
};
extern TwoWire Wire;