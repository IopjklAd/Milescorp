#include "vl53l3cx_manager.h"
#include <iostream>
#ifndef EXPECT_XSHUT_GPIO
#define EXPECT_XSHUT_GPIO 16
#endif
uint32_t fakeTime=0;
int resetLevel=HIGH;
bool present=true, busOK=true, ready=false;
int starts=0, rearms=0, reads=0, polls=0, inits=0;
Mvl53Error initError=MVL53_ERR_NONE;
Mvl53Error pollError=MVL53_ERR_NONE;
Mvl53Error readError=MVL53_ERR_NONE;
Mvl53Error rearmError=MVL53_ERR_NONE;
Mvl53MeasurementResult sample;
TwoWire Wire; bool clockOK=true, bufferOK=true; Mvl53Error modeError=MVL53_ERR_NONE, budgetError=MVL53_ERR_NONE;
int passed=0, failed=0;
void check(bool ok,const char* name) {
 std::cout << name << ": " << (ok?"PASS":"FAIL") << std::endl;
 if(ok) ++passed; else ++failed;
}
void tick(Vl53Manager& m,uint32_t dt=0) {
 fakeTime+=dt; m.update();
}
void finishReset(Vl53Manager& m) {
 tick(m,100); tick(m,100); tick(m);
}
int main() {
 Vl53Manager m;
 check(m.state()==VL53_STATE_UNINIT,"01 Initial state");
 m.begin();
 check(m.state()==VL53_STATE_RESET_LOW && resetLevel==LOW,"02 Reset low");
 check(resetOutput==EXPECT_XSHUT_GPIO && resetPin==EXPECT_XSHUT_GPIO,"XSHUT configured output and low pin");
 tick(m,99);
 check(m.state()==VL53_STATE_RESET_LOW,"03 Reset delay");
 tick(m,1);
 check(m.state()==VL53_STATE_RESET_HIGH && resetLevel==HIGH,"04 Reset high");
 check(resetPin==EXPECT_XSHUT_GPIO,"XSHUT high pin");
 tick(m,100); tick(m);
 check(m.isReady() && starts==1 && inits==1,"05 Single initial start");
 tick(m,10);
 check(m.isReady() && polls==1 && reads==0 && rearms==0,"06 Cooperative polling");
 sample.numObjs=1;
 sample.rangeData[0].Range=425;
 sample.rangeData[0].RangeStatus=0;
 ready=true; tick(m,40);
 check(m.lastMeasurement().valid && m.lastMeasurement().distance_mm==425,"07 Valid distance");
 check(m.state()==VL53_STATE_REARM && reads==1 && rearms==0,"08 Read before rearm");
 tick(m);
 check(rearms==1 && starts==1,"09 Single rearm");
 sample.rangeData[0].RangeStatus=6; tick(m,50);
 check(m.lastMeasurement().available && !m.lastMeasurement().valid && m.lastMeasurement().range_status==6,"10 Invalid native status");
 tick(m); sample.numObjs=0; tick(m,50);
 check(m.lastMeasurement().available && !m.lastMeasurement().valid && m.lastMeasurement().range_status==255,"11 No target");
 tick(m); sample.numObjs=1;
 sample.rangeData[0].RangeStatus=0;
 sample.rangeData[0].Range=4001; tick(m,50);
 check(m.lastMeasurement().error==VL53_ERR_OUT_OF_RANGE && !m.lastMeasurement().valid,"12 Out of range");
 tick(m); ready=false;
 uint32_t seq=m.lastMeasurement().sequence;
 tick(m,499);
 check(m.isReady(),"13 Before timeout");
 tick(m,1);
 check(m.state()==VL53_STATE_ERROR && m.lastMeasurement().error==VL53_ERR_TIMEOUT,"14 Timeout");
 check(!m.lastMeasurement().available && m.lastMeasurement().sequence==seq,"15 No fabricated sample");
 tick(m,4999);
 check(m.recoveryCount()==0,"16 Recovery delay");
 tick(m,1);
 check(m.recoveryCount()==1 && m.state()==VL53_STATE_RESET_LOW,"17 Recovery begins");
 finishReset(m);
 check(m.isReady() && starts==2,"18 Recovery success");
 pollError=MVL53_ERR_I2C; present=false; tick(m);
 check(m.isAbsent() && !m.lastMeasurement().available,"19 Bus unavailable");
 tick(m,9999);
 check(m.isAbsent() && m.recoveryCount()==1,"20 Absent retry delay");
 tick(m,1); finishReset(m);
 check(m.isAbsent() && m.recoveryCount()==2,"21 Failed recovery");
 tick(m,1);
 check(m.recoveryCount()==2,"22 No retry storm");
 present=true; pollError=MVL53_ERR_NONE;
 tick(m,9999); finishReset(m);
 check(m.isReady() && starts==3,"23 Sensor returns");
 ready=true; readError=MVL53_ERR_I2C; tick(m);
 check(m.state()==VL53_STATE_ERROR && !m.lastMeasurement().available,"24 Read failure");
 readError=MVL53_ERR_NONE;
 tick(m,5000); finishReset(m);
 sample.rangeData[0].Range=425; tick(m,50);
 rearmError=MVL53_ERR_DRIVER; tick(m);
 check(m.state()==VL53_STATE_ERROR && m.lastMeasurement().error==VL53_ERR_DRIVER,"25 Rearm failure");

 present=true; busOK=false;
 ready=false;
 initError=MVL53_ERR_NONE;
 pollError=MVL53_ERR_NONE;
 readError=MVL53_ERR_NONE;
 rearmError=MVL53_ERR_NONE;

 Vl53Manager bus;
 bus.begin();
 check(bus.state()==VL53_STATE_ERROR && bus.lastMeasurement().error==VL53_ERR_I2C,"26 Bus configuration failure");
 busOK=true;
 tick(bus,5000); finishReset(bus);
 check(bus.isReady(),"27 Bus configuration recovery");

 initError=MVL53_ERR_INIT;
 Vl53Manager init;
 init.begin(); finishReset(init);
 check(init.state()==VL53_STATE_ERROR && init.lastMeasurement().error==VL53_ERR_INIT,"28 ST initialization failure");
 initError=MVL53_ERR_NONE;
 tick(init,5000); finishReset(init);
 check(init.isReady(),"29 ST initialization recovery");

 pollError=MVL53_ERR_I2C; present=true;
 tick(init);
 check(init.state()==VL53_STATE_ERROR && init.lastMeasurement().error==VL53_ERR_I2C,"30 I2C error with responding address");
 pollError=MVL53_ERR_NONE;

 Vl53Manager partial;
 partial.begin(); finishReset(partial);
 ready=true; readError=MVL53_ERR_PARTIAL_READ;
 tick(partial);
 check(partial.state()==VL53_STATE_ERROR && partial.lastMeasurement().error==VL53_ERR_PARTIAL_READ,"31 Partial read");
 readError=MVL53_ERR_NONE;

 Vl53Manager pub;
 pub.begin(); finishReset(pub);
 sample.numObjs=1;
 sample.rangeData[0].Range=425;
 sample.rangeData[0].RangeStatus=0;
 ready=true; tick(pub);
 uint32_t firstSeq=pub.lastMeasurement().sequence;
 unsigned long firstTime=pub.lastMeasurement().sampled_at_ms;
 tick(pub);
 sample.rangeData[0].Range=426;
 tick(pub,50);
 check(pub.lastMeasurement().sequence==firstSeq && pub.lastMeasurement().sampled_at_ms==firstTime && pub.lastMeasurement().distance_mm==425,"32 Publication interval respected");
 tick(pub);
 tick(pub,1950);
 check(pub.lastMeasurement().sequence==firstSeq+2 && pub.lastMeasurement().distance_mm==426,"33 Periodic cache publication");

 int previousStarts=starts;
 pub.begin();
 check(starts==previousStarts && pub.isReady(),"34 Repeated begin ignored");

 fakeTime=UINT32_MAX-50;
 ready=false;
 Vl53Manager wrap;
 wrap.begin();
 tick(wrap,99);
 bool resetEarly=wrap.state()==VL53_STATE_RESET_LOW;
 tick(wrap,1);
 check(resetEarly && wrap.state()==VL53_STATE_RESET_HIGH,"35 Reset timer wraparound");
 tick(wrap,100); tick(wrap);
 check(wrap.isReady(),"36 Initialization after wraparound");

 fakeTime=UINT32_MAX-250;
 Vl53Manager timeoutWrap;
 timeoutWrap.begin(); finishReset(timeoutWrap);
 tick(timeoutWrap,499);
 bool beforeTimeout=timeoutWrap.isReady();
 tick(timeoutWrap,1);
 check(beforeTimeout && timeoutWrap.state()==VL53_STATE_ERROR && timeoutWrap.lastMeasurement().error==VL53_ERR_TIMEOUT,"37 Acquisition timeout wraparound");

 ready=false; present=true; busOK=true;
 Vl53Manager unused;
 unused.update();
 check(unused.state()==VL53_STATE_UNINIT,"38 Update before begin");
 clockOK=false;
 Vl53Manager clockFail;
 clockFail.begin();
 check(clockFail.state()==VL53_STATE_ERROR && clockFail.lastMeasurement().error==VL53_ERR_I2C,"39 Clock failure");
 clockOK=true;
 bufferOK=false;
 Vl53Manager bufferFail;
 bufferFail.begin();
 check(bufferFail.state()==VL53_STATE_ERROR && bufferFail.lastMeasurement().error==VL53_ERR_I2C,"40 Buffer failure");
 bufferOK=true;
 modeError=MVL53_ERR_DRIVER;
 int previousStartCount=starts;
 Vl53Manager modeFail;
 modeFail.begin();
 finishReset(modeFail);
 check(modeFail.state()==VL53_STATE_ERROR && starts==previousStartCount && modeFail.lastMeasurement().error==VL53_ERR_DRIVER,"41 Mode failure");
 modeError=MVL53_ERR_NONE;
 budgetError=MVL53_ERR_DRIVER;
 Vl53Manager budgetFail;
 budgetFail.begin();
 finishReset(budgetFail);
 check(budgetFail.state()==VL53_STATE_ERROR && starts==previousStartCount && budgetFail.lastMeasurement().error==VL53_ERR_DRIVER,"42 Budget failure");
 budgetError=MVL53_ERR_NONE;
 std::cout << "PASSED: " << passed << std::endl;
 std::cout << "FAILED: " << failed << std::endl;
 return failed?1:0;
}