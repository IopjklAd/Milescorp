/*
 * MILES_FIRMWARE — Types communs des capteurs
 * ============================================
 *
 * Définitions partagées entre HttpServer et les gestionnaires de capteurs.
 * Évite les redéfinitions de structures.
 */

#ifndef MILES_SENSOR_TYPES_H
#define MILES_SENSOR_TYPES_H

#include <Arduino.h>

// ---------------------------------------------------------------------------
// Résultat de mesure de distance (VL53L3CX)
// ---------------------------------------------------------------------------
struct DistanceReading {
  bool     available = false;  // Une lecture est disponible
  bool     valid     = false;  // La lecture est valide (dans les bornes, statut OK)
  int16_t  distance_mm = 0;    // Distance en mm (0 si invalide)
  uint32_t sequence  = 0;      // Numéro de séquence
  unsigned long sampled_at_ms = 0; // Horodatage de l'acquisition (millis())
  uint8_t range_status = 255; // No target status available
  String   error;              // Message d'erreur si indisponible
};

// ---------------------------------------------------------------------------
// Résultat de lecture du bouton
// ---------------------------------------------------------------------------
// Boot-local counters from the existing button samples, not GPIO interrupts.
struct ButtonDiagnostics {
  uint32_t samples = 0;
  uint32_t rawEdges = 0;
  uint32_t presses = 0;
  uint32_t releases = 0;
  uint32_t sampledAt = 0;
  uint32_t maxGap = 0;
  bool rawLow = false;
};

struct ButtonReading {
  bool     available = false;  // Une lecture est disponible
  bool     valid     = false;  // La lecture est valide (après anti-rebond)
  int      reading   = 0;      // 0 = relâché, 1 = appuyé
  uint32_t sequence  = 0;      // Numéro de séquence
  unsigned long sampled_at_ms = 0; // Horodatage de l'acquisition
  String   error;              // Message d'erreur si indisponible
};

struct MotionReading : ButtonReading {
  bool changed = false;
  uint32_t changed_at_ms = 0;
};

struct Outputs {
  bool led = false;
  bool armed = false;
  bool busy = false;
  bool fault = false;
  uint32_t submitted = 0;
  uint32_t completed = 0;
};

#endif // MILES_SENSOR_TYPES_H
