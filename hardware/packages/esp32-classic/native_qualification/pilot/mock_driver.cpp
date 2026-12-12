#include "vl53l3cx_pilot.h"
bool busPresent=true;
bool fakeReady=false;
TwoWire Wire;
int calls=0;
VL53LX_Error initStatus=0;
VL53LX_Error operationStatus=0;
MeasurmentResult fakeResult{};
VL53LX_Error VL53L3C::beginChecked(TwoWire&) {
 ++calls; return initStatus;
}
VL53LX_Error VL53L3C::startMeasurement() {
 ++calls; return operationStatus;
}
VL53LX_Error VL53L3C::stopMeasurement() {
 ++calls; return operationStatus;
}
VL53LX_Error VL53L3C::startNextMeasurement() {
 ++calls; return operationStatus;
}
VL53LX_Error VL53L3C::setDistanceMode(DistMode) {
 ++calls; return operationStatus;
}
VL53LX_Error VL53L3C::setTimingBudget(uint32_t) {
 ++calls; return operationStatus;
}
VL53LX_Error VL53L3C::dataIsReadyChecked(bool& ready) {
 ++calls; ready=fakeReady; return operationStatus;
}
VL53LX_Error VL53L3C::getMeasurmentData(MeasurmentResult* r) {
 ++calls;
 if(operationStatus==0 && r) *r=fakeResult;
 return operationStatus;
}