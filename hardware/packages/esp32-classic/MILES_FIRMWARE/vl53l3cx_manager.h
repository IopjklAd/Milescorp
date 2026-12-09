/*
 * MILES_FIRMWARE — Gestionnaire de distance VL53L3CX
 * ==================================================
 *
 * Implémentation indépendante du pilote VL53L3CX avec gestion d'erreurs complète.
 * Né modifie PAS la bibliothèque Arduino globale PWFusion_VL53L3C.
 *
 * Corrections apportées par rapport au pilote original :
 *   1. begin() propage les erreurs du pilote ST (ne les ignore pas)
 *   2. dataIsReady() propage les erreurs I²C
 *   3. RangeStatus est exposé dans le résultat de mesure
 *   4. read() vérifie le nombre d'octets reçus (lectures partielles détectées)
 *   5. Les erreurs I²C sont propagées par la couche plateforme
 *   6. Fonctions temporelles initialisent leurs résultats (pas de retour zéro par défaut)
 *   7. read() utilise le bus I²C sélectionné (pas Wire en dur)
 *   8. Opérations d'initialisation avec timeouts (pas de blocage indéfini)
 *
 * Broches : SDA=GPIO22, SCL=GPIO21, XSHUT=GPIO16, Adresse=0x29
 */

#ifndef MILES_VL53L3CX_MANAGER_H
#define MILES_VL53L3CX_MANAGER_H

#include <Arduino.h>
#include "hardware_config.h"
#include "vl53l3cx_pilot.h"

// ---------------------------------------------------------------------------
// Codes d'erreur du gestionnaire VL53L3CX (repris du pilote indépendant)
// ---------------------------------------------------------------------------
using Vl53Error = Mvl53Error;

// Alias pour rétrocompatibilité avec le code existant (noms VL53_ERR_*).
static const Vl53Error VL53_ERR_NONE          = MVL53_ERR_NONE;
static const Vl53Error VL53_ERR_I2C           = MVL53_ERR_I2C;
static const Vl53Error VL53_ERR_INIT          = MVL53_ERR_INIT;
static const Vl53Error VL53_ERR_NOT_READY     = MVL53_ERR_NOT_READY;
static const Vl53Error VL53_ERR_NO_TARGET     = MVL53_ERR_NO_TARGET;
static const Vl53Error VL53_ERR_OUT_OF_RANGE  = MVL53_ERR_OUT_OF_RANGE;
static const Vl53Error VL53_ERR_TIMEOUT       = MVL53_ERR_TIMEOUT;
static const Vl53Error VL53_ERR_PARTIAL_READ  = MVL53_ERR_PARTIAL_READ;
static const Vl53Error VL53_ERR_SENSOR_ABSENT = MVL53_ERR_SENSOR_ABSENT;

// ---------------------------------------------------------------------------
// Résultat de mesure VL53L3CX (RangeStatus exposé via le pilote indépendant)
// ---------------------------------------------------------------------------
struct Vl53Measurement {
  bool      available   = false;  // Une mesure est disponible
  bool      valid       = false;  // La mesure est valide (dans les bornes, statut OK)
  int16_t   distance_mm = 0;      // Distance en mm (0 si invalide)
  uint8_t   range_status  = 0;    // RangeStatus du pilote ST (exposé, 0 = valide)
  uint32_t  sequence    = 0;      // Numéro de séquence de la mesure
  unsigned long sampled_at_ms = 0; // Horodatage de l'acquisition (millis())
  Vl53Error   error     = VL53_ERR_NONE;
  String        error_message;      // Message d'erreur lisible
};

// ---------------------------------------------------------------------------
// États du gestionnaire
// ---------------------------------------------------------------------------
enum Vl53State {
  VL53_STATE_UNINIT,   // Non initialisé
  VL53_STATE_INITING,  // Initialisation en cours
  VL53_STATE_READY,    // Prêt à mesurer
  VL53_STATE_ERROR,    // Erreur, tentative de récupération
  VL53_STATE_ABSENT    // Capteur absent du bus
};

// ---------------------------------------------------------------------------
// Classe Vl53Manager
// ---------------------------------------------------------------------------
class Vl53Manager {
public:
  Vl53Manager();

  // Initialisation (appelée depuis setup)
  void begin();

  // Traitement non bloquant (appelée depuis loop)
  // Déclenche une acquisition si le délai d'intervalle est écoulé
  void update();

  // État courant
  Vl53State state() const { return _state; }
  bool isReady() const { return _state == VL53_STATE_READY; }
  bool isAbsent() const { return _state == VL53_STATE_ABSENT; }

  // Dernière mesure (cache)
  const Vl53Measurement& lastMeasurement() const { return _lastMeas; }

  // Compteurs d'erreurs
  unsigned int failureCount() const { return _failureCount; }
  unsigned int recoveryCount() const { return _recoveryCount; }

private:
  Vl53State   _state;
  Vl53Measurement _lastMeas;
  uint32_t    _sequence;
  unsigned long _lastMeasureMs;
  unsigned long _lastErrorMs;
  unsigned int  _failureCount;
  unsigned int  _recoveryCount;

  // Pilote VL53L3CX indépendant (encapsule PWFusion_VL53L3C, non modifié).
  MilesVl53Pilot _pilot;
  bool           _pilotInitialized = false;

  // Opérations bas niveau
  bool i2cProbe(uint8_t addr);
  Vl53Error resetSensor();
  Vl53Error initSensor();
  Vl53Error startMeasurement();
  Vl53Error readMeasurement(Vl53Measurement& out);

  // Vérification de présence sur le bus (délégue au pilote).
  bool checkPresence();

  // Helpers
  static const char* errorToString(Vl53Error err);
};

#endif // MILES_VL53L3CX_MANAGER_H