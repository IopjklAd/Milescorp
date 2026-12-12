#pragma once
#include <cstdint>
using VL53LX_Error=int8_t;
using VL53LX_DistanceModes=uint8_t;
constexpr VL53LX_Error VL53LX_ERROR_NONE=0;
constexpr VL53LX_Error VL53LX_ERROR_CONTROL_INTERFACE=-13;
constexpr VL53LX_Error VL53LX_ERROR_INVALID_PARAMS=-4;
constexpr VL53LX_Error VL53LX_ERROR_TIME_OUT=-7;
constexpr uint8_t VL53LX_MAX_RANGE_RESULTS=4;
constexpr uint8_t VL53LX_DISTANCEMODE_SHORT=1;
constexpr uint8_t VL53LX_DISTANCEMODE_MEDIUM=2;
constexpr uint8_t VL53LX_DISTANCEMODE_LONG=3;
constexpr int VL53LX_BYTES_PER_WORD=2;
constexpr int VL53LX_BYTES_PER_DWORD=4;
struct VL53LX_Dev_t { void* pParent=nullptr; };
struct FakeRangeData {
 int16_t RangeMilliMeter=0;
 int16_t RangeMaxMilliMeter=0;
 int16_t RangeMinMilliMeter=0;
 uint32_t AmbientRateRtnMegaCps=0;
 uint32_t SignalRateRtnMegaCps=0;
 uint32_t SigmaMilliMeter=0;
 uint8_t RangeStatus=255;
};
struct VL53LX_MultiRangingData_t {
 uint8_t NumberOfObjectsFound=0;
 FakeRangeData RangeData[4];
};
inline VL53LX_Error VL53LX_software_reset(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_WaitDeviceBooted(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_DataInit(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_StartMeasurement(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_StopMeasurement(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_ClearInterruptAndStartMeasurement(VL53LX_Dev_t*) { return 0; }
inline VL53LX_Error VL53LX_GetMeasurementDataReady(VL53LX_Dev_t*,uint8_t* r) { *r=1; return 0; }
inline VL53LX_Error VL53LX_GetMultiRangingData(VL53LX_Dev_t*,VL53LX_MultiRangingData_t*) { return 0; }
inline VL53LX_Error VL53LX_SetDistanceMode(VL53LX_Dev_t*,VL53LX_DistanceModes) { return 0; }
inline VL53LX_Error VL53LX_SetMeasurementTimingBudgetMicroSeconds(VL53LX_Dev_t*,uint32_t) { return 0; }
inline VL53LX_Error VL53LX_SetTuningParameter(VL53LX_Dev_t*,uint16_t,int32_t) { return 0; }