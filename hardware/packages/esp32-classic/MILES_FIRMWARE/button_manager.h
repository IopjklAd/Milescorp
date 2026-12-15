/*
 * MILES_FIRMWARE — Gestionnaire du bouton
 * ========================================
 *
 * Lecture stable du bouton sur PIN_BUTTON avec anti-rebond non bloquant.
 *
 * Configuration historique :
 *   - GPIO5 ou GPIO26, INPUT_PULLUP
 *   - État actif bas (LOW = appuyé, HIGH = relâché)
 *   - Anti-rebond : 50 ms
 *
 * Représentation numérique :
 *   - 0 : relâché
 *   - 1 : appuyé
 *   - null : mesure indisponible
 *
 * NOTE : Une entrée avec pull-up ne permet pas nécessairement de distinguer
 * un bouton débranché d'un bouton relâché. Les deux états peuvent lire HIGH.
 * Ce gestionnaire ne prétend pas détecter physiquement la présence du bouton.
 */

#ifndef MILES_BUTTON_MANAGER_H
#define MILES_BUTTON_MANAGER_H

#include <Arduino.h>
#include "hardware_config.h"
#include "sensor_types.h"

// ---------------------------------------------------------------------------
// Classe ButtonManager
// ---------------------------------------------------------------------------
class ButtonManager {
public:
  ButtonManager();

  // Initialisation (appelée depuis setup)
  void begin();

  // Traitement non bloquant (appelée depuis loop)
  // Gère l'anti-rebond et met à jour la lecture stable
  void update();

  // État courant
  const ButtonReading& lastReading() const { return _lastReading; }
  const ButtonDiagnostics& diagnostics() const { return _diag; }
  bool isAvailable() const { return _lastReading.available; }
  bool isValid() const { return _lastReading.valid; }
  uint32_t sequence() const { return _lastReading.sequence; }

private:
  ButtonReading _lastReading;
  ButtonDiagnostics _diag;
  uint32_t _sequence;
  bool _rawPressed;
  bool _stablePressed;
  unsigned long _lastChangeMs;

  // Lecture brute du bouton (LOW = appuyé à cause de INPUT_PULLUP)
  bool readRaw() const;
};

#endif // MILES_BUTTON_MANAGER_H