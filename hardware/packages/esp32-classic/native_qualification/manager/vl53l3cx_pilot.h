#pragma once
#include "Arduino.h"
enum Mvl53Error {
 MVL53_ERR_NONE=0, MVL53_ERR_I2C=1, MVL53_ERR_INIT=2,
 MVL53_ERR_NOT_READY=3, MVL53_ERR_NO_TARGET=4,
 MVL53_ERR_OUT_OF_RANGE=5, MVL53_ERR_TIMEOUT=6,
 MVL53_ERR_PARTIAL_READ=7, MVL53_ERR_SENSOR_ABSENT=8,
 MVL53_ERR_DRIVER=9
};
constexpr uint8_t VL53LX_RANGESTATUS_NONE=255;
constexpr uint8_t VL53LX_RANGESTATUS_RANGE_VALID=0;
enum DistMode { DIST_SHORT, DIST_MEDIUM, DIST_LONG };
struct Mvl53RangeData { int16_t Range=0; uint8_t RangeStatus=255; };
struct Mvl53MeasurementResult {
 uint8_t numObjs=0; Mvl53RangeData rangeData[1];
};
extern bool present, busOK, ready, clockOK, bufferOK;
extern int starts, rearms, reads, polls, inits;
extern Mvl53Error initError, pollError, readError, rearmError;
extern Mvl53MeasurementResult sample; extern Mvl53Error modeError, budgetError;
class TwoWire {
public:
 bool begin(int,int) { return busOK; }
 bool setClock(uint32_t) { return clockOK; }
 size_t setBufferSize(size_t n) { return bufferOK ? n : 0; }
 void beginTransmission(uint8_t) {}
 uint8_t endTransmission() { return present ? 0 : 2; }
};
extern TwoWire Wire;
class MilesVl53Pilot {
public:
 Mvl53Error begin(TwoWire&) { ++inits; return initError; }
 Mvl53Error setDistanceMode(DistMode) { return modeError; }
 Mvl53Error setTimingBudget(uint32_t) { return budgetError; }
 Mvl53Error startMeasurement() { ++starts; return MVL53_ERR_NONE; }
 Mvl53Error startNextMeasurement() { ++rearms; return rearmError; }
 bool dataIsReady(Mvl53Error& e) {
  ++polls; e=pollError; return ready && e==MVL53_ERR_NONE;
 }
 Mvl53Error getMeasurmentData(Mvl53MeasurementResult* r) {
  ++reads; if(readError==MVL53_ERR_NONE) *r=sample;
  return readError;
 }
};