#include "motion_manager.h"

void MotionManager::begin(bool fitted) {
  enabled = warming = fitted;
  sample = MotionReading{};
  sample.error = fitted ? "warming_up" : "not_configured";
  if (fitted) pinMode(PIN_PIR, INPUT);
  since = millis();
  candidate = -1;
}

void MotionManager::update() {
  if (!enabled) return;
  const uint32_t now = millis();
  if (warming) {
    if (now - since < PIR_WARMUP_MS) return;
    warming = false;
  }
  const int level = digitalRead(PIN_PIR) == HIGH ? 1 : 0;
  if (candidate != level) {
    candidate = level;
    since = now;
  }
  if (now - since < PIR_FILTER_MS) return;
  const bool edge = sample.available && sample.reading != level;
  if (sample.available && !edge && now - sample.sampled_at_ms < PIR_PERIOD_MS) return;
  if (edge) {
    sample.changed = true;
    sample.changed_at_ms = now;
  }
  sample.available = sample.valid = true;
  sample.reading = level;
  sample.sampled_at_ms = now;
  sample.error = "";
  ++sample.sequence;
}
