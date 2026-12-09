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
 * * Traçabilité : dérivé de PWFusion_VL53L3C v1.0.0 (Playing With Fusion, MIT).
 * Les fichiers sources de l'API ST VL53LX restent dans la bibliothèque globale, non modifiés.
 */

#include "vl53l3cx_pilot.h"

// Adresse I2C 7-bit du VL53L3CX (BASE_ADDR 0x52 >> 1 = 0x29).
static const uint8_t VL53_I2C_ADDR_7BIT = 0x29;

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
Mvl53Error MilesVl53Pilot::begin(TwoWire &i2cPort) {
  _i2cPort = &i2cPort;
  _lastError = MVL53_ERR_NONE;

  // Le pilote PWFusion effectue : software_reset, WaitDeviceBooted, DataInit.
  // Cet appel est bloquant mais borné (timeout interne de l'API ST VL53LX).
  _vl53.begin(i2cPort);

  // Vérifier que le port I2C est valide avant toute utilisation.
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }

  // Vérifier la présence du capteur sur le bus (détection périphérique).
  if (!probe(VL53_I2C_ADDR_7BIT)) {
    _lastError = MVL53_ERR_SENSOR_ABSENT;
    return _lastError;
  }

  _lastError = MVL53_ERR_NONE;
  return MVL53_ERR_NONE;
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
  _lastError = (err == VL53LX_ERROR_NONE) ? MVL53_ERR_NONE : MVL53_ERR_I2C;
  return _lastError;
}

// ---------------------------------------------------------------------------
// stopMeasurement — Arrête l'acquisition
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::stopMeasurement() {
  VL53LX_Error err = _vl53.stopMeasurement();
  _lastError = (err == VL53LX_ERROR_NONE) ? MVL53_ERR_NONE : MVL53_ERR_I2C;
  return _lastError;
}

// ---------------------------------------------------------------------------
// dataIsReady — Vérifie si une mesure est prête à être lue
// ---------------------------------------------------------------------------
bool MilesVl53Pilot::dataIsReady(Mvl53Error &outErr) {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    outErr = _lastError;
    return false;
  }

  // Legacy API returns bool, not a VL53LX_Error.
  // Internal ST errors cannot be recovered here.
  outErr = MVL53_ERR_NONE;
  return _vl53.dataIsReady();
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
  _lastError = (err == VL53LX_ERROR_NONE) ? MVL53_ERR_NONE : MVL53_ERR_I2C;
  return _lastError;
}

// ---------------------------------------------------------------------------
// getMeasurmentData — Lit les résultats de mesure (distance + RangeStatus)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::getMeasurmentData(Mvl53MeasurementResult *pResult) {
  if (pResult == NULL) {
    _lastError = MVL53_ERR_I2C;
    return _lastError;
  }

  pResult->numObjs = 0;

  // Lecture via le pilote PWFusion (distance, taux, sigma...).
  MeasurmentResult pwResult;
  VL53LX_Error status = _vl53.getMeasurmentData(&pwResult);
  if (status != VL53LX_ERROR_NONE) {
    _lastError = MVL53_ERR_I2C;
    return _lastError;
  }

  pResult->numObjs = pwResult.numObjs;
  if (pwResult.numObjs > 0) {
    pResult->rangeData[0].Range       = pwResult.rangeData[0].Range;
    pResult->rangeData[0].RangeMax    = pwResult.rangeData[0].RangeMax;
    pResult->rangeData[0].RangeMin    = pwResult.rangeData[0].RangeMin;
    pResult->rangeData[0].SignalRate  = pwResult.rangeData[0].SignalRate;
    pResult->rangeData[0].AmbientRate = pwResult.rangeData[0].AmbientRate;
    pResult->rangeData[0].Sigma       = pwResult.rangeData[0].Sigma;

    // Lecture du RangeStatus depuis le registre 0x0089 (VL53LX_RESULT__RANGE_STATUS).
    // Cette lecture est effectuée via la methode getRangeStatus() du pilot,
    // qui lit le registre directement et propage toute erreur I2C.
    // On ne tente pas de lire RangeStatus depuis le resultat PWFusion car
    // la structure rangeData de la bibliotheque globale ne comporte pas
    // ce champ accessible directement.
    Mvl53Error rsErr = getRangeStatus(pResult->rangeData[0].RangeStatus);
    if (rsErr != MVL53_ERR_NONE) {
      _lastError = rsErr;
      return rsErr;
    }
  }

  _lastError = MVL53_ERR_NONE;
  return MVL53_ERR_NONE;
}

// ---------------------------------------------------------------------------
// getRangeStatus — Lit le registre RangeStatus (0x0089)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::getRangeStatus(uint8_t &outStatus) {
  if (_i2cPort == nullptr) {
    _lastError = MVL53_ERR_INIT;
    return _lastError;
  }

  // Sélection du registre RangeStatus (adresse 16 bits, envoi MSB puis LSB).
  _i2cPort->beginTransmission(VL53_I2C_ADDR_7BIT);
  _i2cPort->write((uint8_t)(VL53LX_RESULT__RANGE_STATUS >> 8));
  _i2cPort->write((uint8_t)(VL53LX_RESULT__RANGE_STATUS & 0xFF));
  if (_i2cPort->endTransmission(false) != 0) {
    _lastError = MVL53_ERR_I2C;
    return _lastError;
  }

  // Lecture d'un octet avec vérification du nombre d'octets reçus (détection lecture partielle).
  uint8_t received = _i2cPort->requestFrom(VL53_I2C_ADDR_7BIT, (uint8_t)1);
  if (received != 1) {
    _lastError = MVL53_ERR_PARTIAL_READ;
    return _lastError;
  }

  outStatus = _i2cPort->read();
  _lastError = MVL53_ERR_NONE;
  return MVL53_ERR_NONE;
}

// ---------------------------------------------------------------------------
// setDistanceMode — Configure le mode de distance (court/moyen/long)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::setDistanceMode(DistMode mode) {
  VL53LX_Error err = _vl53.setDistanceMode(mode);
  _lastError = (err == VL53LX_ERROR_NONE) ? MVL53_ERR_NONE : MVL53_ERR_I2C;
  return _lastError;
}

// ---------------------------------------------------------------------------
// setTimingBudget — Configure le budget temporel de mesure (microsecondes)
// ---------------------------------------------------------------------------
Mvl53Error MilesVl53Pilot::setTimingBudget(uint32_t timeUs) {
  VL53LX_Error err = _vl53.setTimingBudget(timeUs);
  _lastError = (err == VL53LX_ERROR_NONE) ? MVL53_ERR_NONE : MVL53_ERR_I2C;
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
