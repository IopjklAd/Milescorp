/*
 * MILES_FIRMWARE — Gestionnaire d'émetteur IR
 * ===========================================
 *
 * Interface logicielle pour l'émetteur IR sur GPIO4.
 * Dans cette première version (0.1.0-dev.1), les émissions IR sont
 * DÉSACTIVÉES par défaut. Aucune route HTTP de commande n'est exposée.
 *
 * Broche : GPIO4
 * Fréquence porteuse : 38 kHz
 *
 * Avertissement : ne pas combiner plusieurs mécanismes de génération IR
 * sur le même GPIO.
 */

#ifndef MILES_IR_MANAGER_H
#define MILES_IR_MANAGER_H

#include <Arduino.h>
#include "hardware_config.h"

// ---------------------------------------------------------------------------
// États de l'émetteur IR
// ---------------------------------------------------------------------------
enum IrState {
  IR_STATE_DISABLED,  // Désactivé (configuration par défaut)
  IR_STATE_IDLE,      // Inactif, prêt à émettre
  IR_STATE_ACTIVE     // Émission en cours
};

// ---------------------------------------------------------------------------
// Classe IrManager
// ---------------------------------------------------------------------------
class IrManager {
public:
  IrManager();

  // Initialisation (appelée depuis setup)
  // Configure GPIO4 mais ne démarre aucune émission
  void begin();

  // Traitement non bloquant (appelée depuis loop)
  void update();

  // État
  IrState state() const { return _state; }
  bool isEnabled() const { return _enabled; }

  // Activer/désactiver l'émetteur IR (logiciel uniquement, pas d'émission)
  void setEnabled(bool enabled);

  // Tenter une émission (désactivée par défaut, retourne false si désactivé)
  bool sendNec(uint32_t address, uint32_t command, uint8_t repeats);

private:
  bool _enabled;
  IrState _state;
  unsigned long _activeUntilMs;
};

#endif // MILES_IR_MANAGER_H