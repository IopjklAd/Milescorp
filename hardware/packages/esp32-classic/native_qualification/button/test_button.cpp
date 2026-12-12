#include "button_manager.h"
#include <iostream>
#include <cstdint>
uint32_t fakeTime = 0;
int fakeGPIO = HIGH;
int passed = 0, failed = 0;
void check(bool ok, const char* name) {
  std::cout << name << ": " << (ok ? "PASS" : "FAIL") << std::endl;
  if (ok) ++passed; else ++failed;
}
void tick(ButtonManager& b, uint32_t dt) {
  fakeTime += dt;
  b.update();
}
int main() {
  ButtonManager b;
  check(!b.isAvailable(), "01 Before initialization");
  b.begin();
  tick(b, 49);
  check(!b.isAvailable(), "02 Initial debounce");
  tick(b, 1);
  check(b.isValid() && b.sequence()==1 && b.lastReading().reading==0, "03 Initial reading");
  fakeGPIO=LOW; b.update(); tick(b,49);
  bool early=b.lastReading().reading==0;
  tick(b,1);
  check(early && b.lastReading().reading==1 && b.sequence()==2, "04 Press");
  fakeGPIO=HIGH; b.update(); tick(b,50);
  check(b.lastReading().reading==0 && b.sequence()==3, "05 Release");
  fakeGPIO=LOW; b.update(); tick(b,20);
  fakeGPIO=HIGH; b.update(); tick(b,50);
  check(b.sequence()==3 && b.lastReading().reading==0, "06 Bounce");
  fakeTime=b.lastReading().sampled_at_ms+1999;
  b.update(); early=b.sequence()==3; tick(b,1);
  check(early && b.sequence()==4 && b.lastReading().sampled_at_ms==fakeTime, "07 Heartbeat");
  fakeGPIO=LOW; b.update(); tick(b,50);
  uint32_t seq=b.sequence();
  bool held=true;
  for(int i=0;i<10;++i) {
    tick(b,2000);
    held=held && b.lastReading().reading==1 && b.sequence()==seq+i+1 && b.lastReading().sampled_at_ms==fakeTime;
  }
  check(held, "08 Long press");
  seq=b.sequence();
  uint32_t stamp=b.lastReading().sampled_at_ms;
  tick(b,100);
  check(b.sequence()==seq && b.lastReading().sampled_at_ms==stamp, "09 Stable identity");
  fakeTime=UINT32_MAX-25; fakeGPIO=HIGH;
  ButtonManager wrap; wrap.begin();
  tick(wrap,49); early=!wrap.isAvailable();
  tick(wrap,1);
  check(early && wrap.isAvailable() && wrap.sequence()==1, "10 Timer wraparound");
  std::cout << "PASSED: " << passed << std::endl;
  std::cout << "FAILED: " << failed << std::endl;
  return failed ? 1 : 0;
}