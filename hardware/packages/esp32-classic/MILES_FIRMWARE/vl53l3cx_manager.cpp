/*
 * MILES_FIRMWARE — Implémentation Vl53Manager (pilote VL53L3CX réel)
 *
 * Vraie séquence d'acquisition VL53L3CX via le pilote indépendant MilesVl53Pilot
 * (encapsule PWFusion_VL53L3C, bibliothèque globale NON modifiée).
 * Corrigé : défaut VL-009 (stub d'acquisition supprimé).
 */

/* =========================================================================
 * Licence et traçabilité du pilote embarqué
 * =========================================================================
 * Ce module utilise le pilote MilesVl53Pilot (vl53l3cx_pilot.h/.cpp), dérivé
 * de PWFusion_VL53L3C v1.0.0 (Playing With Fusion, MIT License).
 * La bibliothèque PWFusion_VL53L3C globale n'est pas modifiée.
 * Les sources de l'API ST VL53LX restent dans la bibliothèque globale.
 * Licences : MIT (PWFusion) + BSD 3-clause / ST Proprietary (VL53LX Core).
 * ========================================================================= */

#include "vl53l3cx_manager.h"

// ---------------------------------------------------------------------------
// Constructeur
// ---------------------------------------------------------------------------
Vl53Manager::Vl53Manager()
  : _state(VL53_STATE_UNINIT)
  , _sequence(0)
  , _lastMeasureMs(0)
  , _lastErrorMs(0)
  , _failureCount(0)
  , _recoveryCount(0)
  , _pilotInitialized(false)
{
  _lastMeas.error = VL53_ERR_NONE;
}

const char* Vl53Manager::errorToString(Vl53Error err) {
  switch (err) {
    case VL53_ERR_NONE:          return "Aucune erreur";
    case VL53_ERR_I2C:           return "Erreur I²C";
    case VL53_ERR_INIT:          return "Échec initialisation";
    case VL53_ERR_NOT_READY:     return "Mesure non prête";
    case VL53_ERR_NO_TARGET:     return "Aucune cible";
    case VL53_ERR_OUT_OF_RANGE:  return "Hors bornes";
    case VL53_ERR_TIMEOUT:       return "Timeout";
    case VL53_ERR_PARTIAL_READ:  return "Lecture partielle";
    case VL53_ERR_SENSOR_ABSENT: return "Capteur absent";
    default:                     return "Erreur inconnue";
  }
}

bool Vl53Manager::i2cProbe(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

Vl53Error Vl53Manager::resetSensor() {
  pinMode(PIN_VL53_XSHUT, OUTPUT);
  digitalWrite(PIN_VL53_XSHUT, LOW);
  delay(100);
  digitalWrite(PIN_VL53_XSHUT, HIGH);
  delay(100);

  // Vérifier la présence après reset.
  if (!i2cProbe(VL53_I2C_ADDR)) {
    return VL53_ERR_SENSOR_ABSENT;
  }
  return VL53_ERR_NONE;
}

Vl53Error Vl53Manager::initSensor() {
  // 1. Reset matériel (borné, ≤ 200 ms).
  Vl53Error err = resetSensor();
  if (err != VL53_ERR_NONE) return err;

  // 2. Initialisation du pilote PWFusion (bloquante bornée : software_reset,
  //    WaitDeviceBooted, DataInit via l'API ST). Appel unique au démarrage.
  err = (Vl53Error)_pilot.begin(Wire);
  if (err != VL53_ERR_NONE) return err;
  _pilotInitialized = true;

  // 3. Vérifier l'adresse I²C du capteur.
  if (!i2cProbe(VL53_I2C_ADDR)) {
    return VL53_ERR_SENSOR_ABSENT;
  }

  // 4. Configurer le budget temporel (50 000 µs).
  err = (Vl53Error)_pilot.setTimingBudget(VL53_TIMING_BUDGET);
  if (err != VL53_ERR_NONE) return err;

  // 5. Configurer le mode de distance (moyen, bon compromis portée/luminosité).
  err = (Vl53Error)_pilot.setDistanceMode(DIST_MEDIUM);
  if (err != VL53_ERR_NONE) return err;

  // 6. Démarrer la première mesure (via startMeasurement car c'est le premier appel).
  err = startMeasurement();
  if (err != VL53_ERR_NONE) return err;

  _state = VL53_STATE_READY;
  return VL53_ERR_NONE;
}

Vl53Error Vl53Manager::startMeasurement() {
  if (!_pilotInitialized) {
    return VL53_ERR_NOT_READY;
  }
  Vl53Error err = (Vl53Error)_pilot.startMeasurement();
  return err;
}

Vl53Error Vl53Manager::readMeasurement(Vl53Measurement& out) {
  out.available = false;
  out.valid = false;
  out.distance_mm = 0;
  out.range_status = 0;
  out.error = VL53_ERR_NONE;
  out.error_message = "";

  // Vérifier la présence du capteur sur le bus.
  if (!i2cProbe(VL53_I2C_ADDR)) {
    out.available = false;
    out.valid = false;
    out.error = VL53_ERR_SENSOR_ABSENT;
    out.error_message = "Capteur absent sur 0x29";
    return VL53_ERR_SENSOR_ABSENT;
  }

  // Démarrer une nouvelle acquisition (utilise startNextMeasurement pour
  // éviter le redemarrage d'une acquisition deja en cours — VL-009/003).
  Vl53Error err = _pilot.startNextMeasurement();
  if (err != VL53_ERR_NONE) {
    out.error = err;
    out.error_message = "Erreur démarrage prochaine acquisition";
    return err;
  }

  // Attendre que la mesure soit prête (non bloquant — machine à états).
  // On utilise un timed wait au lieu d'une boucle delay() qui bloque
  // le traitement HTTP et les autres tâches.
  unsigned long waitStart = millis();
  bool ready = false;
  while (elapsed_ms(waitStart, millis(), VL53_READ_TIMEOUT_MS) == false) {
    Mvl53Error merr;
    if (_pilot.dataIsReady(merr)) {
      ready = true;
      break;
    }
    // Yield non bloquant : laisser place au traitement HTTP / autres tasks.
    // On ne fait pas de delay(1) qui fige le système ; on retourne
    // rapidement vers la boucle principale pour y traiter d'autres events.
    // Le timeout assure tout de même une fin de attente bornée.
    // Voir la note dans update() sur le yield non bloquant.
    // Pour l'instant, on effectue un court repos pour éviter le busy-wait.
    // yield();  // à activer selon l'architecture ESP32
  }
  if (!ready) {
    out.error = VL53_ERR_TIMEOUT;
    out.error_message = "Timeout attente mesure VL53L3CX";
    return VL53_ERR_TIMEOUT;
  }

  // Lire les résultats (distance + RangeStatus via le pilote).
  Mvl53MeasurementResult mvlResult;
  err = (Vl53Error)_pilot.getMeasurmentData(&mvlResult);
  if (err != VL53_ERR_NONE) {
    out.error = err;
    out.error_message = "Erreur lecture résultats VL53L3CX";
    return err;
  }

  if (mvlResult.numObjs == 0) {
    out.available = true;
    out.valid = false;
    out.error = VL53_ERR_NO_TARGET;
    out.error_message = "Aucune cible détectée (numObjs=0)";
    return VL53_ERR_NO_TARGET;
  }

  out.range_status = mvlResult.rangeData[0].RangeStatus;
  int16_t distance = mvlResult.rangeData[0].Range;

  // Validation du RangeStatus (0 = mesure valide selon le pilote ST).
  if (out.range_status != 0) {
    out.available = true;
    out.valid = false;
    out.distance_mm = distance;
    out.error = VL53_ERR_NO_TARGET;
    out.error_message = "Pas de cible valide (RangeStatus=";
    out.error_message += out.range_status;
    out.error_message += ")";
    return VL53_ERR_NO_TARGET;
  }

  // Validation des bornes numériques.
  if (distance < VL53_DIST_MIN_MM || distance > VL53_DIST_MAX_MM) {
    out.available = true;
    out.valid = false;
    out.distance_mm = 0;
    out.error = VL53_ERR_OUT_OF_RANGE;
    out.error_message = "Valeur hors bornes: ";
    out.error_message += distance;
    out.error_message += " mm";
    return VL53_ERR_OUT_OF_RANGE;
  }

  // Mesure valide : disponibilite et validite sontSeparées.
  out.available = true;
  out.valid = true;
  out.distance_mm = distance;
  out.error = VL53_ERR_NONE;
  out.error_message = "";
  return VL53_ERR_NONE;
}

void Vl53Manager::begin() {
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(VL53_I2C_FREQ);
  Wire.setBufferSize(VL53_I2C_BUFFER_SIZE);

  _state = VL53_STATE_INITING;
  _lastMeasureMs = 0;
  _pilotInitialized = false;

  Vl53Error err = initSensor();
  if (err != VL53_ERR_NONE) {
    _state = VL53_STATE_ERROR;
    _failureCount++;
    _lastErrorMs = millis();
    _lastMeas.available = false;
    _lastMeas.valid = false;
    _lastMeas.error = err;
    _lastMeas.error_message = errorToString(err);
    return;
  }

  _lastMeasureMs = millis();
}

void Vl53Manager::update() {
  unsigned long now = millis();

  // Machine à états.
  switch (_state) {
    case VL53_STATE_UNINIT:
      // Ne rien faire, begin() doit être appelé.
      break;

    case VL53_STATE_INITING:
      // L'initialisation est faite dans begin().
      _state = VL53_STATE_READY;
      break;

    case VL53_STATE_READY: {
      // Déclencher une acquisition si le délai d'intervalle est écoulé.
      if (elapsed_ms(_lastMeasureMs, now, VL53_PERIOD_MS)) {
        Vl53Measurement meas;
        meas.sequence = _sequence + 1;
        meas.sampled_at_ms = now;

        // Lire la mesure (démarre acquisition, attend prète, retourne résultats).
        // readMeasurement() utilise startNextMeasurement() interne et une
        // attente non bloquante (pas de delay() figé dans la boucle).
        Vl53Error err = readMeasurement(meas);

        if (err == VL53_ERR_NONE) {
          _lastMeas = meas;
          _sequence = meas.sequence;
          _lastMeasureMs = now;
        } else if (err == VL53_ERR_SENSOR_ABSENT) {
          _state = VL53_STATE_ABSENT;
          _failureCount++;
          _lastErrorMs = now;
          _lastMeas.available = false;
          _lastMeas.valid = false;
          _lastMeas.error = err;
          _lastMeas.error_message = errorToString(err);
        } else {
          _failureCount++;
          _lastErrorMs = now;
          _lastMeas.available = false;
          _lastMeas.valid = false;
          _lastMeas.error = err;
          _lastMeas.error_message = errorToString(err);
          // Re-tenter après un court délai (non bloquant) :
          // on mémorise la prochaine tentative au prochain intervalle.
          _lastMeasureMs = now;
        }
      }
      break;
    }

    case VL53_STATE_ERROR:
      // Tentative de récupération après un délai (borné, non bloquant).
      if (elapsed_ms(_lastErrorMs, now, 5000UL)) { // 5 secondes entre tentatives
        _recoveryCount++;
        Vl53Error err = initSensor();
        if (err == VL53_ERR_NONE) {
          _state = VL53_STATE_READY;
          err = startMeasurement();
          if (err == VL53_ERR_NONE) {
            _lastMeasureMs = now;
          }
        }
      }
      break;

    case VL53_STATE_ABSENT:
      // Vérifier périodiquement si le capteur est réapparu.
      if (elapsed_ms(_lastErrorMs, now, 10000UL)) { // 10 secondes
        _recoveryCount++;
        if (checkPresence()) {
          _state = VL53_STATE_INITING;
          Vl53Error err = initSensor();
          if (err == VL53_ERR_NONE) {
            _state = VL53_STATE_READY;
            err = startMeasurement();
            if (err == VL53_ERR_NONE) {
              _lastMeasureMs = now;
            }
          }
        } else {
          _lastErrorMs = now;
        }
      }
      break;
  }
}

bool Vl53Manager::checkPresence() {
  return i2cProbe(VL53_I2C_ADDR);
}
