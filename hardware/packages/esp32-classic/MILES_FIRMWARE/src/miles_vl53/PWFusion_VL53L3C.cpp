/***************************************************************************
* File Name: PWFusion_VL53L3C.cpp
* Processor/Platform: Sparkfun RedBoard Artemis (tested)
* Development Environment: Arduino 1.8.13
*
* Designed for use with with Playing With Fusion VL53L3C TOF sensor
*
*   SEN-36007-L3 VL53L3 Qwiic Time Of Flight Sensor
*   ---> http://www.playingwithfusion.com/productview.php?pdid=22
*
* Copyright © 2020 Playing With Fusion, Inc.
* SOFTWARE LICENSE AGREEMENT: This code is released under the MIT License.
*
* Permission is hereby granted, free of charge, to any person obtaining a
* copy of this software and associated documentation files (the "Software"),
* to deal in the Software without restriction, including without limitation
* the rights to use, copy, modify, merge, publish, distribute, sublicense,
* and/or sell copies of the Software, and to permit persons to whom the
* Software is furnished to do so, subject to the following conditions:
*
* The above copyright notice and this permission notice shall be included in
* all copies or substantial portions of the Software.
*
* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
* IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
* FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
* AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
* LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
* FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
* DEALINGS IN THE SOFTWARE.
* **************************************************************************
* REVISION HISTORY:
* Author        Date      Comments
* J. Leonard    2020Aug   Original version
* 
* Playing With Fusion, Inc. invests time and resources developing open-source
* code. Please support Playing With Fusion and continued open-source 
* development by buying products from Playing With Fusion!
**************************************************************************/
#include "PWFusion_VL53L3C.h"

#define BASE_ADDR 0x52


// Initialize the VL53L3C driver and wait for the sensor to boot.  Note, this
// function will block until the VL53L3C completes its boot sequence.  
void VL53L3C::begin(TwoWire &i2cPort)
{
  (void)beginChecked(i2cPort);
}

VL53LX_Error VL53L3C::beginChecked(TwoWire &i2cPort)
{
  dev = VL53LX_Dev_t{};
  dev.pParent = this;
  _i2cPort = &i2cPort;

  VL53LX_Error status = VL53LX_software_reset(&dev);
  if (status == VL53LX_ERROR_NONE)
    status = VL53LX_WaitDeviceBooted(&dev);
  if (status == VL53LX_ERROR_NONE)
    status = VL53LX_DataInit(&dev);

  if (status != VL53LX_ERROR_NONE)
    _i2cPort = nullptr;
  return status;
}


// Instruct VL53L3C to begin capture distance measurments
VL53LX_Error VL53L3C::startMeasurement()
{
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_StartMeasurement(&dev);
}


// Instruct VL53L3C to stop capturing distance measurments and enter
// low power comsumption state.
VL53LX_Error VL53L3C::stopMeasurement()
{
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_StopMeasurement(&dev);
}


// Return true if a distance measurment is complete and ready to be 
// read
bool VL53L3C::dataIsReady()
{
  bool ready = false;
  return dataIsReadyChecked(ready) == VL53LX_ERROR_NONE
      && ready;
}

VL53LX_Error VL53L3C::dataIsReadyChecked(bool &ready)
{
  ready = false;
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  uint8_t rawReady = 0;

  VL53LX_Error status =
      VL53LX_GetMeasurementDataReady(&dev, &rawReady);

  if (status == VL53LX_ERROR_NONE)
    ready = rawReady != 0;

  return status;
}


// Instruct the VL53L3C to begine a new distance measurment
VL53LX_Error VL53L3C::startNextMeasurement()
{
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_ClearInterruptAndStartMeasurement(&dev);
}


// Return the measured distance(s) from the VL53L3C sensor
VL53LX_Error VL53L3C::getMeasurmentData(MeasurmentResult *pResult)
{
  VL53LX_MultiRangingData_t rangingData{};
  VL53LX_Error status = VL53LX_ERROR_INVALID_PARAMS;

  if (pResult != NULL)
  {
    pResult->numObjs = 0;
    if (!_i2cPort)
      return VL53LX_ERROR_CONTROL_INTERFACE;

    status = VL53LX_GetMultiRangingData(&dev, &rangingData);

    if (status == VL53LX_ERROR_NONE)
    {
      if (rangingData.NumberOfObjectsFound > VL53LX_MAX_RANGE_RESULTS)
        return VL53LX_ERROR_INVALID_PARAMS;

      pResult->numObjs = rangingData.NumberOfObjectsFound;
      for (uint8_t i = 0; i < pResult->numObjs; ++i)
      {
        pResult->rangeData[i].AmbientRate = (float)rangingData.RangeData[i].AmbientRateRtnMegaCps / 65536.0;
        pResult->rangeData[i].Range       = rangingData.RangeData[i].RangeMilliMeter;
        pResult->rangeData[i].RangeStatus =
            rangingData.RangeData[i].RangeStatus;
        pResult->rangeData[i].RangeMax    = rangingData.RangeData[i].RangeMaxMilliMeter;
        pResult->rangeData[i].RangeMin    = rangingData.RangeData[i].RangeMinMilliMeter;
        pResult->rangeData[i].Sigma       = (float)rangingData.RangeData[i].SigmaMilliMeter / 65536.0;
        pResult->rangeData[i].SignalRate  = (float)rangingData.RangeData[i].SignalRateRtnMegaCps / 65536.0;
      }
    }
  }

  return status;
}


// Set the distance mode.  Short mode works the best in all lighting conditions,
// but the maximum measurable distance is limited.  Long mode can measure the furthest,
// but may not function properly in brightly lit enviroments.
VL53LX_Error VL53L3C::setDistanceMode(DistMode mode)
{
  VL53LX_DistanceModes internalMode;

  internalMode = (mode == DIST_SHORT) ? VL53LX_DISTANCEMODE_SHORT :
                    (mode == DIST_MEDIUM) ? VL53LX_DISTANCEMODE_MEDIUM : VL53LX_DISTANCEMODE_LONG;

  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_SetDistanceMode(&dev, internalMode);
}


// Set the measuremnt sample period in microseconds.  Longer periods result in 
// more accurate measurements.
VL53LX_Error VL53L3C::setTimingBudget(uint32_t timeUs)
{
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_SetMeasurementTimingBudgetMicroSeconds(&dev, timeUs);
}


// See VL53L3C C API documentation for more information
VL53LX_Error VL53L3C::setTuningParameter(uint16_t paramId, int32_t value)
{
  if (!_i2cPort)
    return VL53LX_ERROR_CONTROL_INTERFACE;

  return VL53LX_SetTuningParameter(&dev, paramId, value);
}


// Arduino-ESP32 4.0.0: flush clears txLength. A zero-byte STOP probes
// the address and releases the Wire lock without sending a register prefix.
static void discardIncompleteFrame(TwoWire &bus)
{
  bus.flush();
  bus.endTransmission(true);
}

// Write raw I2C data to the VL53L3C
bool VL53L3C::write(uint16_t index, uint8_t *pData, uint32_t count)
{
  if (!_i2cPort || (!pData && count) || count > 254)
    return true;

  _i2cPort->beginTransmission(BASE_ADDR >> 1);

  bool ok = _i2cPort->write(uint8_t(index >> 8)) == 1;
  ok = (_i2cPort->write(uint8_t(index & 0xFF)) == 1) && ok;

  if (count)
    ok = (_i2cPort->write(pData, count) == count) && ok;

  if (!ok) {
    discardIncompleteFrame(*_i2cPort);
    return true;
  }
  return _i2cPort->endTransmission(true) != 0;
}


// Read raw I2C data from the VL53L3C
bool VL53L3C::read(uint16_t index, uint8_t *pData, uint32_t count)
{
  if (!_i2cPort || (!pData && count) || count > 256)
    return true;

  if (count == 0)
    return false;

  _i2cPort->beginTransmission(BASE_ADDR >> 1);

  bool ok = _i2cPort->write(uint8_t(index >> 8)) == 1;
  ok = (_i2cPort->write(uint8_t(index & 0xFF)) == 1) && ok;

  if (!ok) {
    discardIncompleteFrame(*_i2cPort);
    return true;
  }

  if (_i2cPort->endTransmission(false) != 0)
    return true;

  size_t received = _i2cPort->requestFrom(
      uint8_t(BASE_ADDR >> 1), size_t(count));

  if (received != count) {
    while (_i2cPort->available())
      _i2cPort->read();
    return true;
  }

  uint8_t buffer[256];

  for (uint32_t i = 0; i < count; ++i) {
    int value = _i2cPort->read();
    if (value < 0)
      return true;
    buffer[i] = uint8_t(value);
  }

  memcpy(pData, buffer, count);
  return false;
}
