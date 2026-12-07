/*
 * MILES - Telecommande IR autonome (ESP32 Dev Module)
 *
 * Broches :
 *   IR      : GPIO4
 *   Bouton  : GPIO5 (INPUT_PULLUP vers GND)
 *   LED     : GPIO13 (330 ohms en serie)
 */

#include <Arduino.h>
#include <IRremote.hpp>

static const int PIN_IR      = 4;
static const int PIN_BUTTON  = 5;
static const int PIN_LED     = 13;

#define IR_PROTOCOL "NEC"
#define IR_NEC_ADDRESS 0x20DF
#define IR_NEC_COMMAND 0x10
static bool irConfigured = true;

static const unsigned long DEBOUNCE_MS = 50;
static const unsigned long LED_ON_MS   = 2000;

bool buttonRaw = false;
bool buttonStable = false;
unsigned long buttonLastChange = 0;
bool irSentForThisPress = false;

unsigned long ledUntilMs = 0;
bool ledOn = false;
unsigned long lastDebugMs = 0;
bool irCarrierActive = false;
unsigned long irCarrierUntilMs = 0;

char cmdBuffer[64];
size_t cmdLen = 0;

static void ledWrite(bool on) {
  ledOn = on;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

static void sendIR(const char *source) {
  if (!irConfigured) {
    Serial.println(F("[IR] ERREUR : code television non configure"));
    return;
  }
  if (strcmp(source, "BOUTON") == 0) {
    Serial.println(F("[BOUTON] APPUI DETECTE"));
  } else {
    Serial.println(F("[IR] Test manuel"));
  }
  Serial.println(F("[IR] Protocole : NEC"));
  Serial.print(F("[IR] Adresse   : 0x")); Serial.println(IR_NEC_ADDRESS, HEX);
  Serial.print(F("[IR] Commande  : 0x")); Serial.println(IR_NEC_COMMAND, HEX);
  Serial.println(F("[IR] Trame     : 0x20DF10EF"));
  Serial.println(F("[IR] Envoi commande LG NEC"));
  IrSender.sendNEC(IR_NEC_ADDRESS, IR_NEC_COMMAND, 0);
  Serial.println(F("[IR] Transmission terminee"));
  ledWrite(true);
  ledUntilMs = millis() + LED_ON_MS;
  Serial.println(F("[LED] Allumee"));
}

static void sendIRRaw() {
  Serial.println(F("[IR] Envoi brut NEC 0x20DF10EF"));
  IrSender.sendNECRaw(0x20DF10EFUL, 0);
  Serial.println(F("[IR] Transmission terminee"));
  ledWrite(true);
  ledUntilMs = millis() + LED_ON_MS;
  Serial.println(F("[LED] Allumee"));
}

static void handleButton() {
  unsigned long now = millis();
  bool rawPressed = (digitalRead(PIN_BUTTON) == LOW);
  if (rawPressed != buttonRaw) {
    buttonRaw = rawPressed;
    buttonLastChange = now;
  }
  if ((now - buttonLastChange) >= DEBOUNCE_MS && buttonRaw != buttonStable) {
    buttonStable = buttonRaw;
    if (buttonStable) {
      if (!irSentForThisPress) {
        irSentForThisPress = true;
        sendIR("BOUTON");
      }
    } else {
      irSentForThisPress = false;
      Serial.println(F("[BOUTON] RELACHE"));
    }
  }
}

static void processCommand(const char *cmd) {
  if (strcmp(cmd, "status") == 0) {
    Serial.print(F("IR configure : "));
    Serial.println(irConfigured ? F("OUI") : F("NON"));
    Serial.print(F("Protocole    : ")); Serial.println(F(IR_PROTOCOL));
    Serial.print(F("Adresse NEC  : 0x")); Serial.println(IR_NEC_ADDRESS, HEX);
    Serial.print(F("Commande NEC : 0x")); Serial.println(IR_NEC_COMMAND, HEX);
  } else if (strncmp(cmd, "set_code ", 9) == 0) {
    Serial.println(F("Usage : modifier IR_CODE et irConfigured dans le source pour une configuration durable."));
  } else if (strcmp(cmd, "ir_test") == 0) {
    sendIR("TEST");
  } else if (strcmp(cmd, "ir_raw") == 0) {
    sendIRRaw();
  } else if (strcmp(cmd, "ir_carrier") == 0) {
    Serial.println(F("[IR] Test porteuse 38 kHz pendant 1 s"));
    ledcAttach(PIN_IR, 38000, 8);
    ledcWrite(PIN_IR, 128);
    irCarrierActive = true;
    irCarrierUntilMs = millis() + 1000;
  } else if (strcmp(cmd, "help") == 0) {
    Serial.println(F("Commandes : status, ir_test, ir_raw, help"));
  } else if (strlen(cmd) != 0) {
    Serial.print(F("Inconnu : ")); Serial.println(cmd);
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  ledWrite(false);
  IrSender.begin(PIN_IR);
  Serial.print(F("[DEBUG] GPIO5 initial = "));
  Serial.println(digitalRead(PIN_BUTTON) ? F("HIGH") : F("LOW"));
  Serial.println(F("[MILES] Systeme pret"));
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
  if (now - lastDebugMs >= 500) {
    lastDebugMs = now;
    Serial.print(F("[DEBUG] GPIO5 = "));
    Serial.println(digitalRead(PIN_BUTTON) ? F("HIGH") : F("LOW"));
  }

  handleButton();
  if (ledOn && now >= ledUntilMs) {
    ledWrite(false);
    Serial.println(F("[LED] Eteinte"));
  }
  if (irCarrierActive && now >= irCarrierUntilMs) {
    ledcWrite(PIN_IR, 0);
    irCarrierActive = false;
    Serial.println(F("[IR] Porteuse terminee"));
  }
}
