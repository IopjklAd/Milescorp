/*
 * MILES_FIRMWARE — Configuration matérielle (ESP32 classique)
 * ============================================================
 *
 * Ce fichier définit toutes les constantes matérielles du firmware
 * MILES_FIRMWARE version 0.1.0-dev.2.
 *
 * Broches (ESP32 Dev Module, FQBN esp32:esp32:esp32) :
 *   GPIO4  : Émetteur IR (actionneur, désactivé par défaut)
 *   GPIO5  : Bouton par défaut, GPIO26 sur le banc de comparaison
 *   GPIO13 : LED optionnelle (résistance 220 ohms en série sur le banc M092)
 *   GPIO16 : XSHUT par défaut, GPIO25 si MILES_XSHUT_GPIO=25 (actif bas)
 *   GPIO27 : PIR numérique actif haut
 *   GPIO21 : SCL I²C
 *   GPIO22 : SDA I²C
 *
 * Adresse I²C du VL53L3CX : 0x29
 * Fréquence I²C           : 100 kHz
 * Buffer I²C              : 256 octets
 * Budget temporel VL53    : 50 000 µs
 * Intervalle publication  : 2 secondes (initial)
 *
 * Aucun identifiant Wi-Fi n'est inclus ici. Voir wifi_config.example.h.
 */

#ifndef MILES_HARDWARE_CONFIG_H
#define MILES_HARDWARE_CONFIG_H

#include <Arduino.h>

// ---------------------------------------------------------------------------
// Nom et version du firmware
// ---------------------------------------------------------------------------
static const char FIRMWARE_NAME[]    = "MILES_FIRMWARE";
static const char FIRMWARE_VERSION[] = "0.1.0-dev.2";

// ---------------------------------------------------------------------------
// Broches GPIO
// ---------------------------------------------------------------------------
static const int PIN_IR          = 4;   // Émetteur IR
#ifndef MILES_BUTTON_GPIO
#define MILES_BUTTON_GPIO 5
#endif
static_assert(MILES_BUTTON_GPIO == 5 || MILES_BUTTON_GPIO == 26,
              "MILES_BUTTON_GPIO must be 5 or 26");
static const int PIN_BUTTON = MILES_BUTTON_GPIO;  // INPUT_PULLUP, actif bas
static const int PIN_LED         = 13;  // LED optionnelle
#ifndef MILES_XSHUT_GPIO
#define MILES_XSHUT_GPIO 16
#endif
static_assert(MILES_XSHUT_GPIO == 16 || MILES_XSHUT_GPIO == 25,
              "MILES_XSHUT_GPIO must be 16 or 25");
static const int PIN_VL53_XSHUT = MILES_XSHUT_GPIO;  // Reset actif bas
static const int PIN_I2C_SDA     = 22;  // I²C données
static const int PIN_I2C_SCL     = 21;  // I²C horloge

// ---------------------------------------------------------------------------
// Capteur de distance VL53L3CX
// ---------------------------------------------------------------------------
static const uint8_t VL53_I2C_ADDR         = 0x29;
static const uint32_t VL53_I2C_FREQ        = 100000UL;   // 100 kHz
static const size_t   VL53_I2C_BUFFER_SIZE = 256;        // octets
static const uint32_t VL53_TIMING_BUDGET   = 50000UL;    // µs
static const uint32_t VL53_READ_TIMEOUT_MS = 500UL;      // délai lecture
static const uint32_t VL53_PERIOD_MS       = 2000UL;     // intervalle publication

// Plage de distance valide (mm)
static const int16_t VL53_DIST_MIN_MM = 1;
static const int16_t VL53_DIST_MAX_MM = 4000;

// Seuil de fraîcheur : une mesure valide devient "stale" si son âge dépasse ce seuil (ms).
static const uint32_t SENSOR_STALE_THRESHOLD_MS = 5000;

// ---------------------------------------------------------------------------
// Bouton
// ---------------------------------------------------------------------------
static const uint32_t BUTTON_DEBOUNCE_MS = 50;
static const uint32_t BUTTON_PERIOD_MS = 2000UL;

// ---------------------------------------------------------------------------
// Émetteur IR
// ---------------------------------------------------------------------------
static const uint32_t IR_FREQUENCY_HZ = 38000;
// Opt-in portable bench. The default profile keeps local serial control.
#ifndef MILES_SINGLE_PRESS
#define MILES_SINGLE_PRESS 0
#endif
#ifndef MILES_VOLUME_TEST
#define MILES_VOLUME_TEST 0
#endif
static_assert(MILES_SINGLE_PRESS == 0 ||
              (MILES_SINGLE_PRESS == 1 && MILES_VOLUME_TEST && PIN_BUTTON == 26),
              "Single press requires portable P26 profile");
static_assert(MILES_VOLUME_TEST == 0 || MILES_VOLUME_TEST == 1, "Invalid volume test mode");
// Full M092 rig. Set to 0 at build time for a rig without PIR.
#ifndef MILES_PIR_FITTED
#define MILES_PIR_FITTED 1
#endif
static const int PIN_PIR = 27;
static const uint32_t PIR_WARMUP_MS = 60000;
static const uint32_t PIR_PERIOD_MS = 2000;
static const uint32_t PIR_FILTER_MS = 30;

constexpr bool uniquePins() {
  constexpr int pins[] = {PIN_IR, PIN_BUTTON, PIN_LED, PIN_VL53_XSHUT,
                          PIN_I2C_SDA, PIN_I2C_SCL, PIN_PIR};
  for (unsigned i = 0; i < sizeof(pins)/sizeof(int); ++i)
    for (unsigned j = 0; j < i; ++j)
      if (pins[i] == pins[j]) return false;
  return true;
}
static_assert(uniquePins(), "Conflicting MILES GPIO assignments");

// ---------------------------------------------------------------------------
// Serveur HTTP
// ---------------------------------------------------------------------------
static const uint16_t WEB_PORT           = 80;
static const size_t   MAX_JSON_BODY      = 1024;  // taille max corps JSON POST
static const uint32_t CONNECT_TIMEOUT_MS = 30000UL;
static const uint32_t RECONNECT_INTERVAL_MS = 10000UL;

// ---------------------------------------------------------------------------
// Évitement du débordement de millis()
// (millis() retourne unsigned long, déborde après ~49,7 jours)
// ---------------------------------------------------------------------------
static inline bool elapsed_ms(unsigned long start, unsigned long now, unsigned long interval) {
  // Gère correctement le débordement de millis() (arithmétique modulaire)
  return (now - start) >= interval;
}

#endif // MILES_HARDWARE_CONFIG_H
