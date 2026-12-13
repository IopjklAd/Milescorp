#include "ir_manager.h"
#include "motion_manager.h"
#include "led_manager.h"
#include <iostream>

unsigned long clockMs = UINT32_MAX-100;
int buttonLevel = HIGH;
unsigned passed, failed;
void check(bool ok, const char* text) {
  std::cout << (ok ? "PASS " : "FAIL ") << text << '\n';
  ok ? ++passed : ++failed;
}

int main() {
  IrManager ir;
  auto send = [&](const char* command) {
    Serial.input = command;
    while (Serial.available()) ir.update();
  };
  ir.begin();
  check(!ir.status().armed && writes == 0 && !ir.status().fault, "safe setup and carrier");
  send("NEC 01 02\n");
  check(!writes, "disarmed");
  send("ARM IR\n");
  clockMs += 5000;
  send("NEC 01 02\n");
  check(!writes && !ir.status().armed, "arm expiry across wrap");
  send("ARM IR\nNEC 0G FF\nNEC 00 FF\n");
  check(!writes, "invalid line consumes arm");
  send("ARM IR\n012345678901234567890NEC 10 20\n");
  check(!writes && !ir.status().armed, "overflow discarded");
  send("ARM IR\nNE");
  clockMs += 2001;
  send("C 00 FF\n");
  check(!writes, "partial command expired");
  send("ARM IR\r\nNEC 01 02\r\n");
  check(writes == 1 && ir.status().busy && !ir.status().armed, "one submission");
  bool nec = sent && sent[0].duration0 == 9000 && sent[0].duration1 == 4500 &&
             sent[33].duration0 == 560 && sent[33].level1 == 0;
  for (int i = 0; nec && i < 32; ++i) {
    auto x = sent[i+1];
    nec = x.level0 && !x.level1 && x.duration0 == 560 &&
          x.duration1 == ((0xFD02FE01UL >> i & 1) ? 1690 : 560);
  }
  check(nec, "NEC timing and byte order");
  send("ARM IR\nNEC 01 02\n");
  check(writes == 1 && !ir.status().armed, "busy exclusion");
  clockMs += 250;
  ir.update();
  check(ir.status().fault && !ir.status().completed, "completion timeout");
  send("ARM IR\nNEC 01 02\n");
  check(writes == 1, "fault latched");
  initOk = false;
  ir.begin();
  send("ARM IR\nNEC 01 02\n");
  check(ir.status().fault && writes == 1, "missing RMT resource");
  initOk = true;
  sendOk = false;
  ir.begin();
  send("ARM IR\nNEC 01 02\n");
  check(ir.status().fault && !ir.status().submitted, "start failure");
  MotionManager pir;
  pir.begin(false);
  pir.update();
  check(!pir.lastReading().available && pir.lastReading().error == "not_configured", "missing PIR");
  clockMs = UINT32_MAX-200;
  pir.begin(true);
  LedManager led;
  led.begin();
  clockMs += 500;
  led.update(false, false, false, false);
  check(led.isOn(), "offline blink across wrap");
  led.update(true, false, false, false);
  check(!led.isOn(), "station online");
  led.update(true, false, false, true);
  check(led.isOn(), "IR indication");
  led.update(true, false, true, false);
  check(led.isOn(), "button indication");
  clockMs += 59500;
  pir.update();
  clockMs += 30;
  pir.update();
  check(pir.lastReading().available && pir.lastReading().sequence == 1, "warmup across wrap");
  pir.begin(true);
  check(!pir.lastReading().available && !pir.lastReading().changed, "restart");
  std::cout << "PASSED: " << passed << "\nFAILED: " << failed << '\n';
  return failed != 0;
}
