/*
 * MILES_FIRMWARE - VL53L3CX acquisition manager
 *
 * Uses the local PWFusion/ST driver.
 * Normal ranging uses cooperative polling.
 * ST initialization and individual I2C calls may block.
 */

#ifndef MILES_VL53L3CX_MANAGER_H
#define MILES_VL53L3CX_MANAGER_H

#include <Arduino.h>
#include "hardware_config.h"
#include "vl53l3cx_pilot.h"

using Vl53Error = Mvl53Error;

static const Vl53Error VL53_ERR_NONE = MVL53_ERR_NONE;
static const Vl53Error VL53_ERR_I2C = MVL53_ERR_I2C;
static const Vl53Error VL53_ERR_INIT = MVL53_ERR_INIT;
static const Vl53Error VL53_ERR_NOT_READY = MVL53_ERR_NOT_READY;
static const Vl53Error VL53_ERR_NO_TARGET = MVL53_ERR_NO_TARGET;
static const Vl53Error VL53_ERR_OUT_OF_RANGE = MVL53_ERR_OUT_OF_RANGE;
static const Vl53Error VL53_ERR_TIMEOUT = MVL53_ERR_TIMEOUT;
static const Vl53Error VL53_ERR_PARTIAL_READ = MVL53_ERR_PARTIAL_READ;
static const Vl53Error VL53_ERR_SENSOR_ABSENT = MVL53_ERR_SENSOR_ABSENT;
static const Vl53Error VL53_ERR_DRIVER = MVL53_ERR_DRIVER;

struct Vl53Measurement {
  bool available = false;
  bool valid = false;
  int16_t distance_mm = 0;
  uint8_t range_status = VL53LX_RANGESTATUS_NONE;
  uint32_t sequence = 0;
  unsigned long sampled_at_ms = 0;
  Vl53Error error = VL53_ERR_NONE;
  String error_message;
};

enum Vl53State {
  VL53_STATE_UNINIT,
  VL53_STATE_INITING,
  VL53_STATE_READY,
  VL53_STATE_ERROR,
  VL53_STATE_ABSENT,
  VL53_STATE_RESET_LOW,
  VL53_STATE_RESET_HIGH,
  VL53_STATE_REARM
};

class Vl53Manager {
public:
  Vl53Manager();

  void begin();
  void update();

  Vl53State state() const { return _state; }

  bool isReady() const {
    return _state == VL53_STATE_READY ||
           _state == VL53_STATE_REARM;
  }

  bool isAbsent() const {
    return _state == VL53_STATE_ABSENT;
  }

  const Vl53Measurement& lastMeasurement() const {
    return _lastMeas;
  }

  unsigned int failureCount() const {
    return _failureCount;
  }

  unsigned int recoveryCount() const {
    return _recoveryCount;
  }

private:
  Vl53State _state = VL53_STATE_UNINIT;
  Vl53Measurement _lastMeas;

  uint32_t _sequence = 0;

  unsigned long _stateSinceMs = 0;
  unsigned long _acquisitionStartMs = 0;
  unsigned long _lastPublishMs = 0;

  unsigned int _failureCount = 0;
  unsigned int _recoveryCount = 0;

  bool _hasPublished = false;
  bool _busReady = false;

  MilesVl53Pilot _pilot;

  static constexpr uint32_t RESET_DELAY_MS = 100;
  static constexpr uint32_t ERROR_RETRY_MS = 5000;
  static constexpr uint32_t ABSENT_RETRY_MS = 10000;

  bool configureBus();
  bool i2cProbe(uint8_t addr);

  void enterState(Vl53State state);
  void beginReset();
  void fail(Vl53Error error);

  Vl53Error initSensor();
  Vl53Error readMeasurement(Vl53Measurement& out);

  void publishMeasurement(const Vl53Measurement& measurement);

  static const char* errorToString(Vl53Error error);
};

#endif
