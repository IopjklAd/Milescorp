/*
 * MILES_FIRMWARE — Implémentation du pilote VL53L3CX indépendant (MilesVl53Pilot)
 * ==============================================================================
 *
 * Ce fichier encapsule la bibliothèque PWFusion_VL53L3C (globale, NON modifiée) et
 * ajoute l'exposition du RangeStatus (registre 0x0089) ainsi que la propagation
 * complète des erreurs. Il réalise une véritable séquence d'acquisition VL53L3CX,
 * corrigeant le défaut VL-009 (stub d'acquisition).
 *
 * Licences conservées :
 *   - PWFusion_VL53L3C : MIT License (Copyright © 2020 Playing With Fusion, Inc.)
 *   - VL53LX Core (ST) : BSD 3-clause ou ST Proprietary, au choix.
 *   - Ce fichier d'adaptation : interne MILES (dérivé des sources ci-dessus).
 *
 * Traçabilité : dérivé de PWFusion_VL53L3C v1.0.0 (Playing With Fusion, MIT).
 * Les fichiers sources de l'API ST VL53LX restent dans la bibliothèque globale, non modifiés.
 */

#include "vl53l3cx_pilot.h"

// Adresse I2C 7-bit du VL53L3CX (BASE_ADDR 0x52 >> 1 = 0x29).
static const uint8_t VL53_I2C_ADDR_7BIT = 0x29;

static Mvl53Error mapStError(VL53LX_Error status)
{
  if (status == VL53LX_ERROR_NONE)
    return MVL53_ERR_NONE;

  if (status == VL53LX_ERROR_CONTROL_INTERFACE)
    return MVL53_ERR_I2C;

  if (status == VL53LX_ERROR_TIME_OUT)
    return MVL53_ERR_TIMEOUT;

  return MVL53_ERR_DRIVER;
}

// ---------------------------------------------------------------------------
// Constructeur
// ---------------------------------------------------------------------------
MilesVl53Pilot::MilesVl53Pilot()
  : _i2cPort(nullptr)
  , _lastError(MVL53_ERR_NONE)
{
}

// ---------------------------------------------------------------------------
// begin — Initialisation (bloquante bornée, appel unique au démarrage)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::begin(TwoWire &i2cPort)
{
  _i2cPort = &i2cPort;

  if (!probe(VL53_I2C_ADDR_7BIT)) {
    _i2cPort = nullptr;
    _lastError = MVL53_ERR_SENSOR_ABSENT;
    return _lastError;
  }

  _lastError = mapStError(_vl53.beginChecked(i2cPort));
  if (_lastError != MVL53_ERR_NONE) {
    _i2cPort = nullptr;
  }
  return _lastError;
}

// ---------------------------------------------------------------------------
// startMeasurement — Démarre une acquisition de distance
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::startMeasurement() {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }
  VL53LX_Error err = _vl53.startMeasurement();
  _lastError = mapStError(err);
  return _lastError;
}

// ---------------------------------------------------------------------------
// stopMeasurement — Arrête l'acquisition
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::stopMeasurement() {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }
  VL53LX_Error err = _vl53.stopMeasurement();
  _lastError = mapStError(err);
  return _lastError;
}

// ---------------------------------------------------------------------------
// dataIsReady — Vérifie si une mesure est prête à être lue
// ---------------------------------------------------------------------------
bool MilesVl53Pilot::dataIsReady(Mvl53Error &outErr)
{
  if (!_i2cPort) {
    _lastError = MVL53_ERR_INIT;
    outErr = _lastError;
    return false;
  }

  bool ready = false;

  _lastError = mapStError(_vl53.dataIsReadyChecked(ready));
  outErr = _lastError;

  return outErr == MVL53_ERR_NONE && ready;
}

// ---------------------------------------------------------------------------
// startNextMeasurement — Nettoie l'interruption et relance une acquisition
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::startNextMeasurement() {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }
  VL53LX_Error err = _vl53.startNextMeasurement();
  _lastError = mapStError(err);
  return _lastError;
}

// ---------------------------------------------------------------------------
// getMeasurmentData — Lit les résultats de mesure (distance + RangeStatus)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::getMeasurmentData(
    Mvl53MeasurementResult *pResult)
{
  if (!pResult || !_i2cPort) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }

  *pResult = Mvl53MeasurementResult{};
  pResult->rangeData[0].RangeStatus = VL53LX_RANGESTATUS_NONE;

  MeasurmentResult result{};

  _lastError =
      mapStError(_vl53.getMeasurmentData(&result));

  if (_lastError != MVL53_ERR_NONE)
    return _lastError;

  pResult->numObjs = result.numObjs;

  if (result.numObjs > 0) {
    const RangeData &src = result.rangeData[0];
    Mvl53RangeData &dst = pResult->rangeData[0];

    dst.Range = src.Range;
    dst.RangeMin = src.RangeMin;
    dst.RangeMax = src.RangeMax;
    dst.SignalRate = src.SignalRate;
    dst.AmbientRate = src.AmbientRate;
    dst.Sigma = src.Sigma;
    dst.RangeStatus = src.RangeStatus;
  }

  return MVL53_ERR_NONE;
}

// ---------------------------------------------------------------------------
// getRangeStatus — Lit le registre RangeStatus (0x0089)
// ---------------------------------------------------------------------------


// ---------------------------------------------------------------------------
// setDistanceMode — Configure le mode de distance (court/moyen/long)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::setDistanceMode(DistMode mode) {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }
  VL53LX_Error err = _vl53.setDistanceMode(mode);
  _lastError = mapStError(err);
  return _lastError;
}

// ---------------------------------------------------------------------------
// setTimingBudget — Configure le budget temporel de mesure (microsecondes)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::setTimingBudget(uint32_t timeUs) {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }
  VL53LX_Error err = _vl53.setTimingBudget(timeUs);
  _lastError = mapStError(err);
  return _lastError;
}

// ---------------------------------------------------------------------------
// probe — Vérifie la présence du capteur sur le bus (adresse I2C)
// ---------------------------------------------------------------------------
bool MilesVl53Pilot::probe(uint8_t addr) {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return false;
  }
  _i2cPort->beginTransmission(addr);
  return (_i2cPort->endTransmission() == 0);
}

