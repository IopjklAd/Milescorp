#include "button_manager.h"
#ifndef EXPECT_BUTTON_GPIO
#define EXPECT_BUTTON_GPIO 5
#endif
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
  check(configuredPin==EXPECT_BUTTON_GPIO && readPin==EXPECT_BUTTON_GPIO && configuredMode==INPUT_PULLUP,
        "11 Selected input and pullup");
  check(wrap.diagnostics().maxGap==49, "12 Diagnostic timer wraparound");
  fakeTime=0;
  b.begin(); tick(b,50);
  for(int i=1;i<52;++i) tick(b,2000);
  check(b.sequence()==52 && b.lastReading().reading==0, "13 Resting sequence 52");
  for(int i=52;i<65;++i) tick(b,2000);
  check(b.sequence()==65 && b.isValid() && !b.lastReading().reading &&
        b.diagnostics().rawEdges==0 && b.diagnostics().presses==0,
        "14 Heartbeats 52 to 65, no electrical change");
  fakeGPIO=LOW; tick(b,10); tick(b,30);
  fakeGPIO=HIGH; tick(b,10); tick(b,50);
  check(b.diagnostics().rawEdges==2 && !b.diagnostics().rawLow &&
        !b.diagnostics().presses && b.sequence()==65, "15 Short raw pulse filtered");
  fakeGPIO=LOW; tick(b,10);
  check(b.diagnostics().rawLow && !b.lastReading().reading, "16 Low before debounce");
  tick(b,50); tick(b,2000);
  fakeGPIO=HIGH; tick(b,10); tick(b,50);
  check(b.lastReading().reading==0 && b.diagnostics().presses==1 &&
        b.diagnostics().releases==1 && b.diagnostics().rawEdges==4,
        "17 Press between polls retained exactly once");
  b.begin(); tick(b,50);
  check(b.diagnostics().samples==2 && !b.diagnostics().rawEdges &&
        !b.diagnostics().presses && !b.diagnostics().releases, "18 New run resets counters");
  fakeGPIO=LOW; b.begin(); tick(b,50);
  check(b.lastReading().reading==1 && !b.diagnostics().presses,
        "19 Boot held is a level, not a rising event");
  std::cout << "PASSED: " << passed << std::endl;
  std::cout << "FAILED: " << failed << std::endl;
  return failed ? 1 : 0;
}