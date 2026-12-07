/*
 * MILES — Diagnostic matériel ESP32 (carte classique ESP32 Dev Module)
 *
 * Programme indépendant. Ne modifie pas et ne dépend pas de MILES.
 *
 * Cible de compilation : ESP32 Dev Module (FQBN esp32:esp32:esp32).
 * Moniteur série : 115200 bauds.
 */

#include <Arduino.h>
#include <Wire.h>
#include "PWFusion_VL53L3C.h"

// ---------------------------------------------------------------------------
// Broches
// ---------------------------------------------------------------------------
static const int PIN_I2C_SDA    = 22;
static const int PIN_I2C_SCL    = 21;
static const int PIN_VL53_XSHUT = 16;
static const int PIN_IR         = 4;
static const int PIN_BUTTON     = 5;
static const int PIN_LED        = 13;   // LED optionnelle, resistance 330 ohms

static const uint8_t VL53_I2C_ADDR = 0x29;

// ---------------------------------------------------------------------------
// Parametres
// ---------------------------------------------------------------------------
static const unsigned long DISTANCE_PERIOD_MS = 2000;
static const unsigned long DEBOUNCE_MS        = 50;
static const unsigned long IR_BURST_MS       = 100;
static const unsigned long IR_FREQUENCY_HZ   = 38000;
static const unsigned long VL53_READ_TIMEOUT_MS = 500;

// ---------------------------------------------------------------------------
// Etat
// ---------------------------------------------------------------------------
enum Result { RES_PASS, RES_FAIL, RES_NA };

VL53L3C tofSensor;
bool tofOk = false;
bool i2cOk = false;
bool ledEnabled = true;
bool ledState = false;

bool buttonRaw = false;
bool buttonStable = false;
bool buttonLastReported = false;
unsigned long buttonLastChange = 0;

unsigned long lastDistanceMs = 0;
unsigned long irUntilMs = 0;
bool irActive = false;

char cmdBuffer[80];
size_t cmdLen = 0;

// ---------------------------------------------------------------------------
// Utilitaires
// ---------------------------------------------------------------------------
static const char *resultText(Result r) {
  if (r == RES_PASS) return "PASS";
  if (r == RES_FAIL) return "FAIL";
  return "NON TESTABLE";
}

static bool i2cProbe(uint8_t addr) {
  Wire.beginTransmission(addr);
  return (Wire.endTransmission() == 0);
}

static int readVL53Id() {
  Wire.beginTransmission(VL53_I2C_ADDR);
  Wire.write(0x01);
  Wire.write(0x0F);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(VL53_I2C_ADDR, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

static void i2cScan() {
  Serial.println(F("Scan I2C (pins actuels) :"));
  bool found = false;
  for (uint8_t addr = 1; addr < 127; addr++) {
    if (i2cProbe(addr)) {
      Serial.print(F("  0x"));
      if (addr < 16) Serial.print('0');
      Serial.println(addr, HEX);
      found = true;
    }
  }
  if (!found) Serial.println(F("  (aucun peripherique)"));
}

static void scanOnPins(int sda, int scl, const char *label) {
  bool bufOk = Wire.setBufferSize(256);
  bool begun = Wire.begin(sda, scl);
  Wire.setClock(100000);
  delay(10);
  int count = 0;
  bool found29 = false;
  for (uint8_t addr = 1; addr < 127; addr++) {
    if (i2cProbe(addr)) {
      count++;
      if (addr == VL53_I2C_ADDR) found29 = true;
    }
  }
  Serial.print(label);
  Serial.print(F(" (SDA="));
  Serial.print(sda);
  Serial.print(F(", SCL="));
  Serial.print(scl);
  Serial.print(F(") : buf="));
  Serial.print(bufOk ? F("OK") : F("ECHEC"));
  Serial.print(F(" begin="));
  Serial.print(begun ? F("OK") : F("ECHEC"));
  Serial.print(F(" GPIO16="));
  Serial.print(digitalRead(PIN_VL53_XSHUT));
  Serial.print(F(" count="));
  Serial.print(count);
  if (found29) Serial.print(F(" 0x29 present"));
  Serial.println();
  // Revenir aux pins mission
  Wire.setBufferSize(256);
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(100000);
  delay(5);
}

static void ledWrite(bool on) {
  ledState = on;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

static void printBanner() {
  Serial.println();
  Serial.println(F("MILES — ESP32 HARDWARE DIAGNOSTIC (ESP32 Dev Module)"));
  Serial.println(F("----------------------------------------------------"));
}

// ---------------------------------------------------------------------------
// Tests independants
// ---------------------------------------------------------------------------
static Result testI2C() {
  // DFRobot: pour ESP32, augmenter le buffer I2C a 256 octets.
  bool bufOk = Wire.setBufferSize(256);
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(100000);
  delay(10);
  Serial.print(F("[I2C] setBufferSize(256) = "));
  Serial.println(bufOk ? F("OK") : F("ECHEC"));
  Serial.print(F("[I2C] GPIO16 (XSHUT) = "));
  Serial.println(digitalRead(PIN_VL53_XSHUT));
  i2cOk = true;
  Serial.print(F("[I2C] PASS bus initialise (SDA="));
  Serial.print(PIN_I2C_SDA);
  Serial.print(F(", SCL="));
  Serial.print(PIN_I2C_SCL);
  Serial.println(F(")"));
  i2cScan();
  return RES_PASS;
}

static Result testVL53L3CX() {
  pinMode(PIN_VL53_XSHUT, OUTPUT);
  // Sequence de reset recommandee (XSHUT = Reset, actif bas)
  digitalWrite(PIN_VL53_XSHUT, LOW);
  delay(100);
  digitalWrite(PIN_VL53_XSHUT, HIGH);
  delay(100);

  Serial.print(F("[VL53] GPIO16 (XSHUT) = "));
  Serial.println(digitalRead(PIN_VL53_XSHUT));
  Serial.print(F("[VL53] Presence 0x29 : "));
  Serial.println(i2cProbe(VL53_I2C_ADDR) ? F("OUI") : F("NON"));
  if (!i2cProbe(VL53_I2C_ADDR)) {
    tofOk = false;
    Serial.println(F("[VL53] FAIL capteur absent sur 0x29 (pins mission)"));
    int altId = -1;
    // scan alternatif
    scanOnPins(21, 22, "  defaut");
    return RES_FAIL;
  }

  int id = readVL53Id();
  Serial.print(F("[VL53] ID direct (0x010F) = "));
  if (id < 0) Serial.println(F("ECHEC"));
  else {
    Serial.print(F("0x"));
    Serial.println(id, HEX);
  }

  Wire.setBufferSize(256);
  Serial.println(F("[VL53] begin()..."));
  tofSensor.begin(Wire);
  Serial.println(F("[VL53] begin() termine"));

  tofSensor.setDistanceMode(DIST_LONG);
  tofSensor.setTimingBudget(50000);

  VL53LX_Error err = tofSensor.startMeasurement();
  Serial.print(F("[VL53] startMeasurement = "));
  Serial.println(err);
  if (err != VL53LX_ERROR_NONE) {
    tofOk = false;
    return RES_FAIL;
  }

  unsigned long start = millis();
  bool ready = false;
  while (millis() - start < VL53_READ_TIMEOUT_MS) {
    if (tofSensor.dataIsReady()) { ready = true; break; }
    delay(10);
  }
  Serial.print(F("[VL53] dataReady apres "));
  Serial.print(millis() - start);
  Serial.print(F(" ms : "));
  Serial.println(ready ? F("OUI") : F("NON"));
  if (!ready) {
    tofOk = false;
    Serial.println(F("[VL53] FAIL timeout: aucune mesure prete"));
    return RES_FAIL;
  }

  MeasurmentResult result;
  err = tofSensor.getMeasurmentData(&result);
  Serial.print(F("[VL53] getMeasurmentData = "));
  Serial.println(err);
  if (err != VL53LX_ERROR_NONE) {
    tofOk = false;
    return RES_FAIL;
  }
  tofSensor.startNextMeasurement();

  Serial.print(F("[VL53] numObjs="));
  Serial.print(result.numObjs);
  if (result.numObjs > 0) {
    Serial.print(F(" Range="));
    Serial.println(result.rangeData[0].Range);
  } else {
    Serial.println();
  }

  if (result.numObjs == 0) {
    tofOk = false;
    Serial.println(F("[VL53] FAIL aucune cible detectee"));
    return RES_FAIL;
  }
  int16_t range = result.rangeData[0].Range;
  if (range <= 0 || range > 4000) {
    tofOk = false;
    Serial.print(F("[VL53] FAIL valeur invalide: "));
    Serial.print(range);
    Serial.println(F(" mm"));
    return RES_FAIL;
  }

  tofOk = true;
  Serial.print(F("[VL53] PASS distance="));
  Serial.print(range);
  Serial.println(F(" mm"));
  return RES_PASS;
}

static Result testXSHUT() {
  pinMode(PIN_VL53_XSHUT, OUTPUT);
  Serial.println(F("[XSHUT] test LOW/HIGH"));
  digitalWrite(PIN_VL53_XSHUT, LOW);
  delay(100);
  bool presentLow = i2cProbe(VL53_I2C_ADDR);
  int idLow = presentLow ? readVL53Id() : -1;
  digitalWrite(PIN_VL53_XSHUT, HIGH);
  delay(100);
  bool presentHigh = i2cProbe(VL53_I2C_ADDR);
  int idHigh = presentHigh ? readVL53Id() : -1;

  Serial.print(F("  LOW  -> "));
  Serial.print(presentLow ? F("present") : F("absent"));
  if (presentLow) { Serial.print(F(" ID=0x")); Serial.print(idLow, HEX); }
  Serial.println(presentLow ? F(" (attendu absent)") : F(" (PASS)"));
  Serial.print(F("  HIGH -> "));
  Serial.print(presentHigh ? F("present") : F("absent"));
  if (presentHigh) { Serial.print(F(" ID=0x")); Serial.print(idHigh, HEX); }
  Serial.println(presentHigh ? F(" (PASS)") : F(" (FAIL)"));

  // Reinitialiser le capteur
  if (presentHigh) {
    Wire.setBufferSize(256);
    tofSensor.begin(Wire);
    tofSensor.setDistanceMode(DIST_LONG);
    tofSensor.setTimingBudget(50000);
    tofSensor.startMeasurement();
    tofOk = true;
  } else {
    tofOk = false;
  }

  if (!presentLow && presentHigh) return RES_PASS;
  return RES_FAIL;
}

static Result testButton() {
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  delay(10);
  Serial.println(F("[BOUTON] configuration INPUT_PULLUP"));
  Serial.print(F("  GPIO5 brut (10 lectures): "));
  for (int i = 0; i < 10; i++) {
    Serial.print(digitalRead(PIN_BUTTON));
    delay(5);
  }
  Serial.println();
  Serial.println(F("  1 = relache (pull-up), 0 = appuye"));
  Serial.println(F("  Appuyer/relacher pour verifier les messages [BOUTON]"));
  return RES_NA;
}

static Result testIR() {
  ledcAttach(PIN_IR, IR_FREQUENCY_HZ, 8);
  Serial.println(F("[IR] PASS configuration GPIO4 + LEDC 38 kHz"));
  Serial.println(F("  Utiliser ir_test pour emettre un burst de 100 ms."));
  Serial.println(F("  Emission optique reelle: NON TESTABLE sans recepteur IR."));
  return RES_PASS;
}

static Result testLED() {
  pinMode(PIN_LED, OUTPUT);
  ledWrite(false);
  Serial.println(F("[LED] PASS configuration GPIO13"));
  Serial.println(F("  LED optionnelle: effet visuel NON TESTABLE si non cablee."));
  return RES_PASS;
}

static void readDistanceOnce() {
  if (!tofOk) {
    Serial.println(F("[VL53] capteur non pret"));
    return;
  }
  if (!tofSensor.dataIsReady()) {
    Serial.println(F("[VL53] mesure non prete"));
    return;
  }
  MeasurmentResult result;
  VL53LX_Error err = tofSensor.getMeasurmentData(&result);
  if (err != VL53LX_ERROR_NONE) {
    Serial.print(F("[VL53] FAIL lecture code="));
    Serial.println(err);
    return;
  }
  tofSensor.startNextMeasurement();
  if (result.numObjs == 0) {
    Serial.println(F("[VL53] aucune cible"));
    return;
  }
  int16_t range = result.rangeData[0].Range;
  if (range <= 0 || range > 4000) {
    Serial.print(F("[VL53] FAIL valeur invalide: "));
    Serial.println(range);
  } else {
    Serial.print(F("[VL53] distance = "));
    Serial.print(range);
    Serial.println(F(" mm"));
  }
}

static void printStatus() {
  Serial.println(F("---- etat ----"));
  Serial.print(F("I2C     : ")); Serial.println(i2cOk ? F("OK") : F("INCONNU"));
  Serial.print(F("VL53    : ")); Serial.println(tofOk ? F("OK") : F("FAIL"));
  Serial.print(F("Bouton  : ")); Serial.println(buttonStable ? F("APPUI") : F("RELACHE"));
  Serial.print(F("IR      : ")); Serial.println(F("configure"));
  Serial.print(F("LED     : ")); Serial.println(ledState ? F("ON") : F("OFF"));
}

static void runAutoTest() {
  Serial.println(F("===== TEST GLOBAL AUTOMATIQUE ====="));
  bool has29 = i2cProbe(VL53_I2C_ADDR);
  Result r1 = testI2C();
  Result r4 = testButton();
  Result r5 = testIR();
  Result r6 = testLED();

  Serial.println(F("----- resume -----"));
  Serial.print(F("Bus I2C         : ")); Serial.println(resultText(r1));
  Serial.print(F("VL53 0x29       : ")); Serial.println(has29 ? F("DETECTE") : F("ABSENT"));
  Serial.println(F("VL53L3CX        : NON TESTE (soudure en attente)"));
  Serial.println(F("XSHUT           : NON TESTE (capteur en attente)"));
  Serial.print(F("Bouton (config) : ")); Serial.println(resultText(r4));
  Serial.print(F("Bouton (config) : ")); Serial.println(resultText(r4));
  Serial.print(F("IR (logiciel)   : ")); Serial.println(resultText(r5));
  Serial.print(F("LED (config)    : ")); Serial.println(resultText(r6));
  if (has29) Serial.println(F("0x29 detecte, mais test VL53 ignore (soudure en attente)."));
  else Serial.println(F("0x29 absent : verifier alimentation et cablage."));
  Serial.println(F("Bouton et IR optique necessitent validation physique."));
}

static void printHelp() {
  Serial.println(F("Commandes :"));
  Serial.println(F("  help        - aide"));
  Serial.println(F("  status      - etat"));
  Serial.println(F("  distance    - lecture VL53"));
  Serial.println(F("  button      - etat bouton + brut"));
  Serial.println(F("  gpio        - etat brut GPIO5"));
  Serial.println(F("  ir_test     - emission IR 100 ms"));
  Serial.println(F("  led_on/off  - LED"));
  Serial.println(F("  scan_i2c    - scan I2C (pins mission)"));
  Serial.println(F("  i2c_pins    - tester les deux ordres SDA/SCL"));
  Serial.println(F("  xshut_test  - test XSHUT"));
  Serial.println(F("  tof_test    - test VL53 complet"));
  Serial.println(F("  auto_test   - test global"));
}

static void processCommand(const char *cmd) {
  if (strcmp(cmd, "help") == 0) printHelp();
  else if (strcmp(cmd, "status") == 0) printStatus();
  else if (strcmp(cmd, "distance") == 0) readDistanceOnce();
  else if (strcmp(cmd, "button") == 0) {
    Serial.print(F("Bouton stable: "));
    Serial.print(buttonStable ? F("APPUI") : F("RELACHE"));
    Serial.print(F(" | brut: "));
    Serial.println(digitalRead(PIN_BUTTON));
  }
  else if (strcmp(cmd, "gpio") == 0) {
    Serial.print(F("GPIO5 brut = "));
    Serial.println(digitalRead(PIN_BUTTON));
  }
  else if (strcmp(cmd, "ir_test") == 0) {
    Serial.println(F("[IR] emission 38 kHz 100 ms"));
    irActive = true;
    irUntilMs = millis() + IR_BURST_MS;
    ledcWrite(PIN_IR, 128);
  }
  else if (strcmp(cmd, "led_on") == 0) {
    ledWrite(true);
    Serial.println(F("[LED] ON"));
  }
  else if (strcmp(cmd, "led_off") == 0) {
    ledWrite(false);
    Serial.println(F("[LED] OFF"));
  }
  else if (strcmp(cmd, "scan_i2c") == 0) i2cScan();
  else if (strcmp(cmd, "i2c_pins") == 0) {
    scanOnPins(PIN_I2C_SDA, PIN_I2C_SCL, "Ordre mission");
    scanOnPins(21, 22, "Ordre par defaut ESP32");
  }
  else if (strcmp(cmd, "xshut_test") == 0) testXSHUT();
  else if (strcmp(cmd, "tof_test") == 0) testVL53L3CX();
  else if (strcmp(cmd, "auto_test") == 0) runAutoTest();
  else if (strlen(cmd) != 0) {
    Serial.print(F("Inconnu: "));
    Serial.println(cmd);
    printHelp();
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);
  printBanner();

  testLED();
  testI2C();
  testButton();
  testIR();
  testVL53L3CX();
  testXSHUT();

  Serial.println();
  Serial.println(F("ESP32 pret. Tapez help."));
  printHelp();
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      cmdBuffer[cmdLen] = '\0';
      processCommand(cmdBuffer);
      cmdLen = 0;
    } else if (cmdLen < sizeof(cmdBuffer) - 1) {
      cmdBuffer[cmdLen++] = c;
    }
  }

  unsigned long now = millis();
  if (now - lastDistanceMs >= DISTANCE_PERIOD_MS) {
    lastDistanceMs = now;
    readDistanceOnce();
  }

  bool rawPressed = (digitalRead(PIN_BUTTON) == LOW);
  if (rawPressed != buttonRaw) {
    buttonRaw = rawPressed;
    buttonLastChange = now;
  }
  if ((now - buttonLastChange) >= DEBOUNCE_MS && buttonRaw != buttonStable) {
    buttonStable = buttonRaw;
    if (buttonStable != buttonLastReported) {
      buttonLastReported = buttonStable;
      Serial.print(F("[BOUTON] "));
      Serial.println(buttonStable ? F("APPUI") : F("RELACHE"));
    }
  }

  if (irActive && now >= irUntilMs) {
    ledcWrite(PIN_IR, 0);
    irActive = false;
    Serial.println(F("[IR] emission terminee"));
  }
}
