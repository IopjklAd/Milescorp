#include "ir_manager.h"
#include <cstring>

void IrManager::begin() {
  pinMode(PIN_IR, OUTPUT);
  digitalWrite(PIN_IR, LOW);
  out = Outputs{};
  used = 0;
  discard = false;
  // Core 4.0.0 forwards carrier_level to polarity_active_low.
  ready = rmtInit(PIN_IR, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 1000000) &&
          rmtSetEOT(PIN_IR, LOW) &&
          rmtSetCarrier(PIN_IR, true, false, IR_FREQUENCY_HZ, 0.33f);
  out.fault = !ready;
}

static int hexDigit(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

void IrManager::command(uint32_t now) {
  const bool armed = out.armed;
  out.armed = false;
  if (!ready || out.busy || out.fault || discard) return;
  if (used == 6 && !memcmp(line, "ARM IR", 6)) {
    armedAt = now;
    out.armed = true;
    return;
  }
  if (!armed || used != 9 || memcmp(line, "NEC ", 4) || line[6] != ' ') return;
  const int a = hexDigit(line[4]), b = hexDigit(line[5]);
  const int c = hexDigit(line[7]), d = hexDigit(line[8]);
  if (a < 0 || b < 0 || c < 0 || d < 0) return;
  transmit(16*a + b, 16*c + d, now);
}

void IrManager::transmit(uint8_t address, uint8_t code, uint32_t now) {
  // Standard NEC, complemented bytes, least significant bit first.
  const uint8_t bytes[] = {address, uint8_t(~address), code, uint8_t(~code)};
  auto pulse = [this](int i, int mark, int space) {
    symbols[i].level0 = 1;
    symbols[i].duration0 = mark;
    symbols[i].level1 = 0;
    symbols[i].duration1 = space;
  };
  pulse(0, 9000, 4500);
  for (unsigned i = 0; i < 32; ++i)
    pulse(i+1, 560, (bytes[i/8] & (1u << (i%8))) ? 1690 : 560);
  pulse(33, 560, 560);
  if (!rmtWriteAsync(PIN_IR, symbols, 34)) {
    out.fault = true;
    return;
  }
  startedAt = now;
  out.busy = true;
  ++out.submitted;
}

void IrManager::update() {
  const uint32_t now = millis();
  if (out.busy) {
    if (rmtTransmitCompleted(PIN_IR)) {
      out.busy = false;
      ++out.completed;
    } else if (now - startedAt >= 250) {
      out.busy = false;
      out.fault = true;
    }
  }
  if (out.armed && now - armedAt >= 5000) out.armed = false;
  if (used && now - lineAt >= 2000) discard = true;
  for (int i = 0; i < 32 && Serial.available(); ++i) {
    const int c = Serial.read();
    if (c == '\n') {
      if (used && line[used-1] == '\r') --used;
      command(now);
      discard = false;
      used = 0;
    } else {
      if (!used) lineAt = now;
      if (used < sizeof(line)) line[used++] = char(c);
      else discard = true;
    }
  }
}
