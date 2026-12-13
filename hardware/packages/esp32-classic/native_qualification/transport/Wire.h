#pragma once
#include "Arduino.h"
#include <vector>
class TwoWire {
public:
 uint8_t address=0;
 uint8_t status=0;
 bool stop=true;
 bool shortWrite=false;
 bool shortIndex=false;
 int transmissions=0;
 int requests=0;
 size_t reported=0;
 size_t pos=0;
 std::vector<uint8_t> tx, rx;
 void beginTransmission(uint8_t a) {
  address=a; tx.clear();
 }
 size_t write(uint8_t v) {
  if(shortIndex) return 0;
  tx.push_back(v); return 1;
 }
 size_t write(const uint8_t* p,size_t n) {
  size_t count=shortWrite && n ? n-1 : n;
  for(size_t i=0;i<count;++i) tx.push_back(p[i]);
  return count;
 }
 void flush() { tx.clear(); rx.clear(); pos=0; }
 uint8_t endTransmission(bool s=true) {
  ++transmissions; stop=s; return status;
 }
 size_t requestFrom(uint8_t a,size_t) {
  address=a; ++requests; pos=0; return reported;
 }
 int available() { return int(rx.size()-pos); }
 int read() { return pos<rx.size() ? rx[pos++] : -1; }
};
extern TwoWire Wire;