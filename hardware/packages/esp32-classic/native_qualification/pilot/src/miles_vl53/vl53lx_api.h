#pragma once
#include <cstdint>
using VL53LX_Error = int8_t;
constexpr VL53LX_Error VL53LX_ERROR_NONE=0;
constexpr VL53LX_Error VL53LX_ERROR_CONTROL_INTERFACE=-13;
constexpr VL53LX_Error VL53LX_ERROR_TIME_OUT=-7;
constexpr VL53LX_Error VL53LX_ERROR_INVALID_PARAMS=-4;
constexpr uint8_t VL53LX_MAX_RANGE_RESULTS=4;
constexpr uint8_t VL53LX_RANGESTATUS_NONE=255;
constexpr uint8_t VL53LX_RANGESTATUS_RANGE_VALID=0;
struct VL53LX_Dev_t { void* pParent=nullptr; };