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
  led.update(false, false, false);
  check(led.isOn(), "offline blink across wrap");
  led.update(true, false, false);
  check(!led.isOn(), "station online");
  led.update(true, false, true);
  check(led.isOn(), "IR indication");
  led.update(true, true, false);
  check(led.isOn(), "button indication");
  led.update(true, false, false);
  check(!led.isOn() && ledLevel == LOW, "release clears the LED");
  clockMs += 59500;
  pir.update();
  clockMs += 30;
  pir.update();
  check(pir.lastReading().available && pir.lastReading().sequence == 1, "warmup across wrap");
  pir.begin(true);
  check(!pir.lastReading().available && !pir.lastReading().changed, "restart");
  // TV NEC vectors on the RMT double only. No device or serial port is opened.
  sendOk = true;
  txDone = false;
  ir.begin();
  const unsigned before = writes;
  send("ARM IR\nNEC 20DF 10\n");
  check(writes == before && !ir.status().armed, "reject legacy 16-bit textual address");
  send("ARM IR\nNEC 04 02\n");
  check(writes == before + 1 && ir.status().busy && sent, "one volume-up submission");
  uint32_t chronological = 0, lsbRaw = 0;
  bool timing = sent && sent[0].duration0 == 9000 && sent[0].duration1 == 4500;
  for (unsigned i = 0; sent && i < 32; ++i) {
    const auto& x = sent[i+1];
    timing &= x.level0 && !x.level1 && x.duration0 == 560 &&
              (x.duration1 == 1690 || x.duration1 == 560);
    const uint32_t bit = x.duration1 == 1690;
    chronological = (chronological << 1) | bit;
    lsbRaw |= bit << i;
  }
  check(timing && chronological == 0x20DF40BFu && chronological != 0x20DF10EFu,
        "LG volume up in chronological MSB notation, distinct from power");
  check(lsbRaw == 0xFD02FB04u, "IRremote 4.4.1 NEC raw value");
  txDone = true;
  ir.update();
  send("NEC 04 02\n");
  check(ir.status().completed == 1 && !ir.status().armed && writes == before + 1,
        "local completion consumes arm without repeat");
  ButtonReading key;
  key.valid = key.available = true;
  auto step = [&](uint32_t dt, bool pressed, bool online=true) {
    clockMs += dt;
    key.sampled_at_ms = clockMs;
    key.reading = pressed;
    ir.updateVolumeTest(key, online);
  };
  auto hold = [&]() { step(0,false); step(2500,true); step(5000,false); };
  auto confirm = [&]() { step(1000,true); step(500,false); };
  const unsigned base = writes;
  txDone = false;
  ir.begin();
  step(0,true); step(5000,false); confirm();
  check(writes==base && !ir.status().armed, "boot held cannot arm");
  hold(); step(5000,true); step(500,false);
  check(writes==base && !ir.status().armed, "confirmation timeout");
  hold(); step(1000,true,false); step(500,false);
  check(writes==base && !ir.status().armed, "disconnect cancels");
  hold(); step(100,true); step(400,false);
  check(writes==base && !ir.status().armed, "early tap ignored");
  hold(); step(1000,true); step(2000,false);
  check(writes==base && !ir.status().armed, "long confirmation ignored");
  hold(); step(1000,true); step(100,false);
  check(writes==base && !ir.status().armed, "short glitch ignored");
  hold(); key.valid=false; step(1000,true); key.valid=true; step(500,false);
  check(writes==base && !ir.status().armed, "invalid button cancels");
  hold(); clockMs+=5000; ir.updateVolumeTest(key,true);
  check(writes==base && !ir.status().armed, "stale button cancels");
  step(0,false); step(2500,true); step(8000,false); confirm();
  check(writes==base && !ir.status().armed, "stuck hold rejected");
  ir.begin();
  clockMs=UINT32_MAX-4000;
  hold();
  check(ir.status().armed && writes==base, "deliberate hold across wrap");
  confirm();
  uint32_t volumeRaw=0;
  for (unsigned i=0; sent && i<32; ++i)
    if (sent[i+1].duration1==1690) volumeRaw |= 1u<<i;
  check(writes==base+1 && ir.status().busy && !ir.status().armed &&
        volumeRaw==0xFD02FB04u, "portable volume only");
  txDone=true; step(100,false);
  hold(); confirm();
  check(writes==base+1 && ir.status().completed==1 && !ir.status().armed,
        "portable one shot even after a second gesture");
  sendOk=false;
  ir.begin(); hold(); confirm(); hold(); confirm();
  check(writes==base+2 && ir.status().fault && !ir.status().submitted,
        "failed portable submission never retries");
  ir.begin();
  sendOk = true;
  txDone = false;
  const unsigned initial = writes;
  auto press = [&](bool down) {
    key.reading = down;
    key.sampled_at_ms = clockMs;
    ir.updateSinglePress(key);
  };
  press(true);
  check(writes == initial, "single held on startup");
  press(false); press(true);
  check(writes == initial+1 && ir.status().busy, "single press fires immediately");
  txDone = true;
  clockMs += 100; press(true);
  clockMs += 6000; press(true);
  check(writes == initial+1 && ir.status().completed==1, "no repeat on periodic hold");
  press(false); press(true); press(false);
  check(writes == initial+2 && ir.status().completed==2, "second press without reboot");
  key.valid=false; press(true); key.valid=true; press(true);
  check(writes == initial+2, "invalid press consumed");
  press(false); clockMs+=5000; ir.updateSinglePress(key); press(true);
  check(writes == initial+2, "stale input cannot arm");
  sendOk=false; press(false); press(true); press(false); press(true);
  check(ir.status().fault && writes==initial+3, "no retries after RMT failure");
  std::cout << "PASSED: " << passed << "\nFAILED: " << failed << '\n';
  return failed != 0;
}
