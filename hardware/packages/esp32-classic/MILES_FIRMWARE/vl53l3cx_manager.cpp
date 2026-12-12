/*
 * MILES_FIRMWARE - Cooperative VL53L3CX state machine
 *
 * Driver sources:
 * PWFusion VL53L3C 1.0.0, MIT.
 * ST VL53LX Core, BSD 3-clause option.
 * See src/miles_vl53/LICENSE.txt.
 */

#include "vl53l3cx_manager.h"

Vl53Manager::Vl53Manager() = default;

const char* Vl53Manager::errorToString(Vl53Error error) {
  switch (error) {
    case VL53_ERR_NONE:
      return "";

    case VL53_ERR_I2C:
      return "i2c_error";

    case VL53_ERR_INIT:
      return "initialization_failed";

    case VL53_ERR_NOT_READY:
      return "measurement_not_ready";

    case VL53_ERR_NO_TARGET:
      return "no_valid_target";

    case VL53_ERR_OUT_OF_RANGE:
      return "distance_out_of_range";

    case VL53_ERR_TIMEOUT:
      return "measurement_timeout";

    case VL53_ERR_PARTIAL_READ:
      return "partial_read";

    case VL53_ERR_SENSOR_ABSENT:
      return "sensor_absent";

    case VL53_ERR_DRIVER:
      return "st_driver_error";

    default:
      return "unknown_sensor_error";
  }
}

void Vl53Manager::enterState(Vl53State state) {
  _state = state;
  _stateSinceMs = millis();
}

bool Vl53Manager::configureBus() {
  if (!Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL)) {
    return false;
  }

  if (!Wire.setClock(VL53_I2C_FREQ)) {
    return false;
  }

  if (Wire.setBufferSize(VL53_I2C_BUFFER_SIZE)
      != VL53_I2C_BUFFER_SIZE) {
    return false;
  }

  return true;
}

bool Vl53Manager::i2cProbe(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

void Vl53Manager::beginReset() {
  if (!_busReady) {
    _busReady = configureBus();

    if (!_busReady) {
      fail(VL53_ERR_I2C);
      return;
    }
  }

  pinMode(PIN_VL53_XSHUT, OUTPUT);
  digitalWrite(PIN_VL53_XSHUT, LOW);

  enterState(VL53_STATE_RESET_LOW);
}

void Vl53Manager::fail(Vl53Error error) {
  ++_failureCount;

  // No fabricated distance or successful sample.
  // Keep the last published acquisition identity.
  _lastMeas.available = false;
  _lastMeas.valid = false;
  _lastMeas.distance_mm = 0;
  _lastMeas.range_status = VL53LX_RANGESTATUS_NONE;
  _lastMeas.error = error;
  _lastMeas.error_message = errorToString(error);

  _hasPublished = false;

  if (error == VL53_ERR_SENSOR_ABSENT) {
    enterState(VL53_STATE_ABSENT);
  } else {
    enterState(VL53_STATE_ERROR);
  }
}

Vl53Error Vl53Manager::initSensor() {
  if (!i2cProbe(VL53_I2C_ADDR)) {
    return VL53_ERR_SENSOR_ABSENT;
  }

  Vl53Error error = _pilot.begin(Wire);

  if (error != VL53_ERR_NONE) {
    return error;
  }

  // Configure mode before timing budget.
  error = _pilot.setDistanceMode(DIST_MEDIUM);

  if (error != VL53_ERR_NONE) {
    return error;
  }

  error = _pilot.setTimingBudget(VL53_TIMING_BUDGET);

  if (error != VL53_ERR_NONE) {
    return error;
  }

  // Exactly one initial start per successful initialization.
  return _pilot.startMeasurement();
}

Vl53Error Vl53Manager::readMeasurement(
    Vl53Measurement& out) {

  out = Vl53Measurement{};

  Mvl53MeasurementResult result{};

  Vl53Error error =
      _pilot.getMeasurmentData(&result);

  if (error != VL53_ERR_NONE) {
    return error;
  }

  // The driver returned a real acquisition.
  out.available = true;
  out.sequence = ++_sequence;
  out.sampled_at_ms = millis();

  if (result.numObjs == 0) {
    out.error = VL53_ERR_NO_TARGET;
    out.error_message = "no_target";

    // 255: no per-target status available.
    return VL53_ERR_NONE;
  }

  // Retain the current first-target policy.
  const Mvl53RangeData& target = result.rangeData[0];

  out.range_status = target.RangeStatus;
  out.distance_mm = target.Range;

  // Conservative validity policy:
  // only fully validated ST status 0 is accepted.
  if (target.RangeStatus != VL53LX_RANGESTATUS_RANGE_VALID) {
    out.error = VL53_ERR_NO_TARGET;

    out.error_message = "invalid_range_status_";
    out.error_message += String(
        static_cast<unsigned int>(target.RangeStatus));

    return VL53_ERR_NONE;
  }

  if (target.Range < VL53_DIST_MIN_MM ||
      target.Range > VL53_DIST_MAX_MM) {

    out.error = VL53_ERR_OUT_OF_RANGE;
    out.error_message = errorToString(out.error);

    return VL53_ERR_NONE;
  }

  out.valid = true;

  return VL53_ERR_NONE;
}

void Vl53Manager::publishMeasurement(
    const Vl53Measurement& measurement) {

  const unsigned long now = millis();

  bool changed =
      measurement.available != _lastMeas.available ||
      measurement.valid != _lastMeas.valid ||
      measurement.error != _lastMeas.error ||
      measurement.range_status != _lastMeas.range_status;

  bool due = elapsed_ms(
      _lastPublishMs, now, VL53_PERIOD_MS);

  if (!_hasPublished || changed || due) {
    _lastMeas = measurement;
    _lastPublishMs = now;
    _hasPublished = true;
  }
}

void Vl53Manager::begin() {
  if (_state != VL53_STATE_UNINIT) {
    return;
  }

  _lastMeas = Vl53Measurement{};
  _lastMeas.error = VL53_ERR_NOT_READY;
  _lastMeas.error_message = "initializing";

  beginReset();
}

void Vl53Manager::update() {
  const unsigned long now = millis();

  switch (_state) {
    case VL53_STATE_UNINIT:
      return;

    case VL53_STATE_RESET_LOW:
      if (elapsed_ms(
          _stateSinceMs, now, RESET_DELAY_MS)) {

        digitalWrite(PIN_VL53_XSHUT, HIGH);
        enterState(VL53_STATE_RESET_HIGH);
      }
      return;

    case VL53_STATE_RESET_HIGH:
      if (elapsed_ms(
          _stateSinceMs, now, RESET_DELAY_MS)) {

        enterState(VL53_STATE_INITING);
      }
      return;

    case VL53_STATE_INITING: {
      // ST initialization is synchronous.
      Vl53Error error = initSensor();

      if (error != VL53_ERR_NONE) {
        fail(error);
        return;
      }

      _acquisitionStartMs = millis();
      enterState(VL53_STATE_READY);

      return;
    }

    case VL53_STATE_READY: {
      // One readiness check per loop iteration.
      Mvl53Error pollError = MVL53_ERR_NONE;
      bool ready = _pilot.dataIsReady(pollError);

      if (pollError != MVL53_ERR_NONE) {
        if (pollError == MVL53_ERR_I2C &&
            !i2cProbe(VL53_I2C_ADDR)) {

          fail(VL53_ERR_SENSOR_ABSENT);
        } else {
          fail(pollError);
        }

        return;
      }

      if (!ready) {
        if (elapsed_ms(
            _acquisitionStartMs,
            millis(),
            VL53_READ_TIMEOUT_MS)) {

          fail(VL53_ERR_TIMEOUT);
        }

        return;
      }

      Vl53Measurement measurement;

      Vl53Error error = readMeasurement(measurement);

      if (error != VL53_ERR_NONE) {
        fail(error);
        return;
      }

      // Invalid targets remain real acquisitions.
      publishMeasurement(measurement);

      // Read before clearing the interrupt.
      enterState(VL53_STATE_REARM);

      return;
    }

    case VL53_STATE_REARM: {
      Vl53Error error = _pilot.startNextMeasurement();

      if (error != VL53_ERR_NONE) {
        fail(error);
        return;
      }

      _acquisitionStartMs = millis();
      enterState(VL53_STATE_READY);

      return;
    }

    case VL53_STATE_ERROR:
      if (elapsed_ms(
          _stateSinceMs, now, ERROR_RETRY_MS)) {

        ++_recoveryCount;
        beginReset();
      }
      return;

    case VL53_STATE_ABSENT:
      if (elapsed_ms(
          _stateSinceMs, now, ABSENT_RETRY_MS)) {

        ++_recoveryCount;
        beginReset();
      }
      return;
  }
}
