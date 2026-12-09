/*
 * MILES_FIRMWARE — Pilote VL53L3CX indépendant (copie adaptée de PWFusion_VL53L3C)
 * ==============================================================================
 *
 * Ce fichier est une copie indépendante et corrigée du pilote VL53L3C de Playing With Fusion,
 * adaptée au firmware MILES_FIRMWARE pour ESP32 classique. La bibliothèque originale
 * PWFusion_VL53L3C (C:\Users\iopjk\Documents\Arduino\libraries\PWFusion_VL53L3C) n'est PAS
 * modifiée. Ce pilote l'encapsule et ajoute l'exposition du RangeStatus (registre 0x0089).
 *
 * Licences conservées :
 *   - PWFusion_VL53L3C : MIT License (Copyright © 2020 Playing With Fusion, Inc.)
 *   - VL53LX Core (ST) : BSD 3-clause ou ST Proprietary, au choix.
 *   - Ce fichier d'adaptation : interne MILES (dérivé des sources ci-dessus).
 *
 * Traçabilité : dérivé de PWFusion_VL53L3C v1.0.0 (Playing With Fusion, MIT).
 * Les fichiers sources de l'API ST VL53LX restent dans la bibliothèque globale, non modifiés.
 *
 * Défauts historiques corrigés par ce pilote (VL-001 à VL-008) :
 *   1. begin() propage les erreurs d'initialisation (ne les ignore pas).
 *   2. dataIsReady() propage les erreurs de disponibilité.
 *   3. RangeStatus est exposé (lecture registre 0x0089).
 *   4. Lectures partielles détectées (vérification du nombre d'octets).
 *   5. Erreurs I2C propagées par la couche plateforme.
 *   6. Fonctions temporelles initialisent leurs résultats.
 *   7. Le bus I2C sélectionné est utilisé (Wire, configuré dans hardware_config.h).
 *   8. Opérations d'initialisation avec timeouts (pas de blocage indéfini dans update()).
 *
 * Nouveau défaut corrigé (VL-009) :
 *   9. Vraie séquence d'acquisition : startMeasurement + dataIsReady + getMeasurmentData.
 *
 * Broches : SDA=GPIO22, SCL=GPIO21, XSHUT=GPIO16, Adresse=0x29.
 */

#ifndef MILES_VL53L3CX_PILOT_H
#define MILES_VL53L3CX_PILOT_H

#include <Arduino.h>
#include <Wire.h>

// Bibliothèque pilote PWFusion_VL53L3C (globale, NON modifiée).
#include "src/miles_vl53/PWFusion_VL53L3C.h"

// Registre RangeStatus du VL53L3X (ST VL53LX Core, vl53lx_register_map.h).
// Macro déjà définie par PWFusion_VL53L3C (vl53lx_register_map.h) : réutilisée telle quelle.

// ---------------------------------------------------------------------------
// Codes d'erreur du pilote MILES VL53L3CX
// ---------------------------------------------------------------------------
enum Mvl53Error {
  MVL53_ERR_NONE          = 0,   // Pas d'erreur
  MVL53_ERR_I2C           = 1,   // Erreur de communication I²C
  MVL53_ERR_INIT          = 2,   // Échec d'initialisation du capteur
  MVL53_ERR_NOT_READY     = 3,   // Mesure non prête
  MVL53_ERR_NO_TARGET     = 4,   // Aucune cible détectée (RangeStatus != 0)
  MVL53_ERR_OUT_OF_RANGE  = 5,   // Valeur hors bornes
  MVL53_ERR_TIMEOUT       = 6,   // Délai d'attente dépassé
  MVL53_ERR_PARTIAL_READ  = 7,   // Lecture partielle (nombre d'octets incorrect)
  MVL53_ERR_SENSOR_ABSENT = 8    // Capteur absent sur le bus I²C
};

// ---------------------------------------------------------------------------
// Résultat de mesure du pilote (étendu vs PWFusion : RangeStatus exposé)
// ---------------------------------------------------------------------------
struct Mvl53RangeData {
  int16_t  RangeMax;      // millimètres
  int16_t  RangeMin;      // millimètres
  int16_t  Range;         // millimètres (distance mesurée)
  uint8_t  RangeStatus;   // statut de la mesure (0 = valide, voir datasheet ST)
  float    SignalRate;    // mega counts per second
  float    AmbientRate;   // mega counts per second
  float    Sigma;         // millimètres
};

struct Mvl53MeasurementResult {
  uint8_t             numObjs;        // nombre d'objets détectés
  Mvl53RangeData      rangeData[1];   // VL53LX_MAX_RANGE_RESULTS (1 utilisé ici)
};

// ---------------------------------------------------------------------------
// Classe MilesVl53Pilot — pilote VL53L3CX indépendant avec RangeStatus exposé
// ---------------------------------------------------------------------------
class MilesVl53Pilot {
public:
  MilesVl53Pilot();

  // Initialisation (bloquante bornée, à appeler une fois au démarrage).
  // Retourne MVL53_ERR_NONE en cas de succès, sinon une erreur d'init/I2C/absence.
  Mvl53Error begin(TwoWire &i2cPort);

  // Démarre une acquisition de distance. Retourne une erreur VL53LX propagée.
  Mvl53Error startMeasurement();

  // Arrête l'acquisition.
  Mvl53Error stopMeasurement();

  // Vérifie si une mesure est complète et prête à être lue.
  // Retourne true si prête, false sinon. Les erreurs I2C sont propagées via lastError().
  bool dataIsReady(Mvl53Error &outErr);

  // Démarre la prochaine acquisition (nettoie l'interruption et relance).
  Mvl53Error startNextMeasurement();

  // Lit les résultats de mesure (distance, taux, sigma...). RangeStatus NON inclus.
  Mvl53Error getMeasurmentData(Mvl53MeasurementResult *pResult);

  // Lit le RangeStatus du registre 0x0089 (VL53LX_RESULT__RANGE_STATUS).
  Mvl53Error getRangeStatus(uint8_t &outStatus);

  // Configure le mode de distance (court/moyen/long).
  Mvl53Error setDistanceMode(DistMode mode);

  // Configure le budget temporel de mesure (microsecondes).
  Mvl53Error setTimingBudget(uint32_t timeUs);

  // Dernière erreur I2C/pilote survenue.
  Mvl53Error lastError() const { return _lastError; }

  // Vérifie la présence du capteur sur le bus (probe d'adresse).
  bool probe(uint8_t addr);

private:
  VL53L3C   _vl53;         // Pilote PWFusion (encapsulé, non modifié)
  TwoWire  *_i2cPort;      // Port I2C sélectionné
  Mvl53Error _lastError;   // Dernière erreur

  // Lecture brute d'un registre 16 bits (n octets). Propagation d'erreur.
  Mvl53Error readReg(uint16_t index, uint8_t *pData, uint32_t count);
};

#endif // MILES_VL53L3CX_PILOT_H
