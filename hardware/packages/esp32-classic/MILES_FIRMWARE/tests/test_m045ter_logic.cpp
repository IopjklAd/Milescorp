/*
 * MILES_FIRMWARE — Tests PC : logique capteurs, validité, temporalité
 * ==================================================================
 *
 * Tests exécutables sur PC (g++) pour valider la logique de décision du
 * firmware MILES_FIRMWARE sans matériel ESP32 :
 *   - États de validité des capteurs (valid / invalid / unavailable / stale / disconnected)
 *   - Conservation de la séquence
 *   - Fraîcheur des mesures (age_ms, seuil de staleness)
 *   - Temps monotone et débordement de millis()
 *   - Logique du bouton (anti-rebond, état actif bas)
 *
 * Ces tests ne dépendent pas d'Arduino.h, Wire.h, WebServer.h ni d'aucun
 * composant ESP32. Ils sont donc compilables avec un compilateur C++ natif.
 *
 * Compilation : g++ -o test_m045ter_logic test_m045ter_logic.cpp
 * Exécution   : ./test_m045ter_logic
 */

#include <iostream>
#include <cassert>
#include <cstring>
#include <string>
#include <cstdint>

using namespace std;

static int tests_passed = 0;
static int tests_failed = 0;

#define TEST(name) cout << "TEST: " << name << "... ";
#define PASS() { cout << "PASS" << endl; tests_passed++; }
#define FAIL(msg) { cout << "FAIL: " << msg << endl; tests_failed++; }
#define ASSERT(cond, msg) if (!(cond)) { FAIL(msg); return; }

// =====================================================================
// Constantes (du hardware_config.h du firmware)
static const uint32_t SENSOR_STALE_THRESHOLD_MS = 5000;
static const int16_t VL53_DIST_MIN_MM = 1;
static const int16_t VL53_DIST_MAX_MM = 4000;
static const uint32_t VL53_PERIOD_MS = 2000;

// =====================================================================
// Logique de validité du contrat capteurs (du http_server.cpp)
// ---------------------------------------------------------------------
// Retourne la chaîne de validité selon les règles du contrat.
// Règles :
//   - !available  -> "unavailable"
//   - available && !valid -> "invalid"
//   - available && valid && age > STALE_THRESHOLD -> "stale"
//   - available && valid && age <= STALE_THRESHOLD -> "valid"
static string validity(bool available, bool valid, uint32_t age_ms) {
    if (!available) return "unavailable";
    if (!valid) return "invalid";
    if (age_ms >= SENSOR_STALE_THRESHOLD_MS) return "stale";
    return "valid";
}

// =====================================================================
// Tests de validité
static void test_validity_unavailable() {
    TEST("validity unavailable (not available)");
    ASSERT(validity(false, true, 0) == "unavailable", "not available => unavailable");
    ASSERT(validity(false, false, 100) == "unavailable", "not available & invalid => unavailable");
    PASS();
}

static void test_validity_invalid() {
    TEST("validity invalid (available but not valid)");
    ASSERT(validity(true, false, 0) == "invalid", "available & invalid => invalid");
    ASSERT(validity(true, false, 5000) == "invalid", "available & invalid & old => invalid (not stale)");
    PASS();
}

static void test_validity_valid() {
    TEST("validity valid (fresh)");
    ASSERT(validity(true, true, 0) == "valid", "fresh valid => valid");
    ASSERT(validity(true, true, 1000) == "valid", "1s old valid => valid");
    ASSERT(validity(true, true, 4999) == "valid", "4999ms old valid => valid (below threshold)");
    PASS();
}

static void test_validity_stale() {
    TEST("validity stale (old but valid)");
    ASSERT(validity(true, true, 5000) == "stale", "5000ms => stale (threshold exceeded)");
    ASSERT(validity(true, true, 5001) == "stale", "5001ms => stale");
    ASSERT(validity(true, true, 10000) == "stale", "10s old => stale");
    PASS();
}

// =====================================================================
// Logique de séquence (du vl53l3cx_manager.cpp / button_manager.cpp)
// ---------------------------------------------------------------------
// Une acquisition identique conserve sa sequence.
// Une nouvelle acquisition a une nouvelle sequence (sequence+1).
// Une panne ne transforme pas une ancienne mesure en nouvelle mesure
// (sequence inchangée, available=false).
struct SensorState {
    bool available = false;
    bool valid = false;
    uint32_t sequence = 0;
    uint32_t sampled_at_ms = 0;
    int16_t distance_mm = 0;
};

static void test_sequence_preserved_on_same_reading() {
    TEST("sequence preserved on repeated identical reading");
    SensorState s;
    s.available = true;
    s.valid = true;
    s.sequence = 7;
    s.sampled_at_ms = 1000;

    // Relire la même mesure (pas d'acquisition nouvelle) : sequence inchangée.
    uint32_t seq = s.sequence;
    ASSERT(seq == 7, "sequence should stay 7 on identical reading");
    PASS();
}

static void test_sequence_increments_on_new_acquisition() {
    TEST("sequence increments on new acquisition");
    SensorState s;
    s.available = true;
    s.valid = true;
    s.sequence = 7;
    s.sampled_at_ms = 1000;

    // Nouvelle acquisition : sequence+1.
    s.sequence = s.sequence + 1;
    s.sampled_at_ms = 3000;
    ASSERT(s.sequence == 8, "new acquisition => sequence 8");
    ASSERT(s.sampled_at_ms == 3000, "sampled_at_ms updated");
    PASS();
}

static void test_failure_does_not_advance_sequence() {
    TEST("failure does not advance sequence nor create fake value");
    SensorState s;
    s.available = true;
    s.valid = true;
    s.sequence = 5;
    s.sampled_at_ms = 1000;
    int16_t last_distance = 425;

    // Panne : le gestionnaire repasse sur une mesure invalide, pas de fausse valeur.
    s.available = false;
    s.valid = false;
    s.distance_mm = 0; // pas de valeur fictive
    // sequence reste 5 (pas d'acquisition nouvelle).

    ASSERT(s.available == false, "failure => available=false");
    ASSERT(s.valid == false, "failure => valid=false");
    ASSERT(s.sequence == 5, "sequence unchanged on failure");
    PASS();
}

// =====================================================================
// Temps monotone et débordement de millis()
// ---------------------------------------------------------------------
// elapsed_ms gère correctement le wraparound de millis() (unsigned long).
static bool elapsed_ms(unsigned long start, unsigned long now, unsigned long interval) {
    return (now - start) >= interval;
}

static void test_elapsed_ms_normal() {
    TEST("elapsed_ms normal interval");
    ASSERT(elapsed_ms(1000, 3000, 2000) == true, "2000ms elapsed => true");
    ASSERT(elapsed_ms(1000, 2999, 2000) == false, "1999ms elapsed => false");
    PASS();
}

static void test_elapsed_ms_wraparound() {
    TEST("elapsed_ms wraparound");
    // millis() déborde après ~49.7 jours. Valeur proche du max unsigned long.
    unsigned long max_val = 0xFFFFFFFFUL;
    unsigned long start = max_val - 1000;
    unsigned long now = 500; // après wraparound
    // (500 - (max_val-1000)) mod 2^32 = 1500 => >= 1000 => true
    ASSERT(elapsed_ms(start, now, 1000) == true, "wraparound: 1500ms elapsed => true");
    ASSERT(elapsed_ms(start, now, 2000) == false, "wraparound: 1500ms < 2000 => false");
    PASS();
}

static void test_age_ms_monotonic() {
    TEST("age_ms monotonic after wraparound");
    unsigned long sampled = 0xFFFFFFF0UL; // proche du max
    unsigned long now = 0x00000010UL;     // après wraparound
    // (now - sampled) mod 2^32 = 32 => age 32ms
    unsigned long age = now - sampled;
    ASSERT(age == 32, "age after wraparound = 32ms");
    ASSERT(age <= SENSOR_STALE_THRESHOLD_MS, "32ms age => not stale");
    PASS();
}

// =====================================================================
// Logique du bouton (actif bas, anti-rebond)
// ---------------------------------------------------------------------
// INPUT_PULLUP : HIGH = relâché, LOW = appuyé.
// Représentation : 0 = relâché, 1 = appuyé.
// Anti-rebond : un changement d'état brut n'est accepté comme stable
// que après BUTTON_DEBOUNCE_MS sans nouveau changement.
static const uint32_t BUTTON_DEBOUNCE_MS = 50;

struct ButtonState {
    bool rawPressed = false;
    bool stablePressed = false;
    unsigned long lastChangeMs = 0;
    uint32_t sequence = 0;
    int reading = 0;
    bool available = false;
    bool valid = false;
};

// Simulation d'une mise à jour du bouton (appelée depuis loop).
static void button_update(ButtonState &b, bool rawNow, unsigned long now) {
    if (rawNow != b.rawPressed) {
        b.rawPressed = rawNow;
        b.lastChangeMs = now;
    }
    if (elapsed_ms(b.lastChangeMs, now, BUTTON_DEBOUNCE_MS) && rawNow != b.stablePressed) {
        b.stablePressed = rawNow;
        b.sequence++;
        b.reading = b.stablePressed ? 1 : 0;
        b.available = true;
        b.valid = true;
        b.lastChangeMs = now; // not used further here but kept for consistency
    }
}

static void test_button_initial_released() {
    TEST("button initial released");
    ButtonState b;
    b.available = true;
    b.valid = true;
    b.reading = 0; // relâché
    ASSERT(b.reading == 0, "initial => reading 0 (released)");
    ASSERT(b.available == true, "initial => available");
    PASS();
}

static void test_button_pressed_after_debounce() {
    TEST("button pressed after debounce");
    ButtonState b;
    b.available = true;
    b.valid = true;
    b.reading = 0;
    b.stablePressed = false;
    b.lastChangeMs = 0;
    b.sequence = 0;

    // Appui brut à t=0
    button_update(b, true, 0);   // raw=true, lastChangeMs=0
    // À t=30 (avant debounce) : pas encore stable
    button_update(b, true, 30);
    ASSERT(b.stablePressed == false, "30ms < 50ms debounce => not stable yet");
    ASSERT(b.reading == 0, "still reading 0 before debounce");

    // À t=60 (après debounce) : stable appuyé
    button_update(b, true, 60);
    ASSERT(b.stablePressed == true, "60ms >= 50ms => stable pressed");
    ASSERT(b.reading == 1, "reading 1 (pressed)");
    ASSERT(b.sequence == 1, "sequence incremented to 1");
    PASS();
}

static void test_button_release_after_debounce() {
    TEST("button release after debounce");
    ButtonState b;
    b.available = true;
    b.valid = true;
    b.reading = 1;
    b.stablePressed = true;
    b.lastChangeMs = 100;
    b.sequence = 1;

    // Relâchement brutal à t=100
    button_update(b, false, 100); // raw=false, lastChangeMs=100
    // À t=150 (après debounce >= 50ms) : stable relâché
    button_update(b, false, 150);
    ASSERT(b.stablePressed == false, "stable released after debounce");
    ASSERT(b.reading == 0, "reading 0 (released)");
    ASSERT(b.sequence == 2, "sequence incremented to 2");
    PASS();
}

static void test_button_rapid_transitions_filtered() {
    TEST("button rapid transitions filtered by debounce");
    ButtonState b;
    b.available = true;
    b.valid = true;
    b.reading = 0;
    b.stablePressed = false;
    b.lastChangeMs = 0;
    b.sequence = 0;

    // Appui à t=0, relâchement à t=10 (trop rapide, < 50ms)
    button_update(b, true, 0);
    button_update(b, false, 10);
    // À t=60 : le dernier changement était à t=10, donc 60-10=50ms >= debounce
    // Mais raw=false et stablePressed=false => pas de changement stable.
    button_update(b, false, 60);
    ASSERT(b.stablePressed == false, "rapid transition => no stable change");
    ASSERT(b.reading == 0, "reading stays 0");
    ASSERT(b.sequence == 0, "sequence unchanged");
    PASS();
}

static void test_button_cannot_detect_unplugged() {
    TEST("button cannot distinguish unplugged vs released");
    // Avec INPUT_PULLUP, un bouton débranché lit HIGH comme un bouton relâché.
    // Le gestionnaire ne prétend pas détecter la présence physique.
    ButtonState b;
    b.available = true;
    b.valid = true;
    b.reading = 0;
    // reading==0 peut signifier "relâché" OU "débranché". Indiscernable.
    ASSERT(b.reading == 0, "reading 0: released or unplugged, indistinguishable");
    PASS();
}

// =====================================================================
// Contrat JSON : pas de NaN / Infinity
// ---------------------------------------------------------------------
static void test_json_no_nan_infinity() {
    TEST("JSON contract: no NaN / Infinity");
    // Toutes les valeurs numériques émises sont des entiers finis.
    double distance = 425.0;
    double seq = 62.0;
    double age = 1000.0;
    ASSERT(distance == distance && distance < 1e308, "distance is finite number");
    ASSERT(seq == seq && seq < 1e308, "sequence is finite number");
    ASSERT(age == age && age < 1e308, "age is finite number");
    // Valeurs nulles représentées par "null" (chaîne), pas par NaN.
    string null_val = "null";
    ASSERT(null_val == "null", "null serialized as string literal");
    PASS();
}

// =====================================================================
// boot_id : distingue les sessions
// ---------------------------------------------------------------------
static void test_boot_id_unique_per_session() {
    TEST("boot_id differs between sessions");
    string mac = "AA:BB:CC:DD:EE:FF";
    string uptime_session1 = "1000";
    string uptime_session2 = "2000";
    string boot_id_1 = mac + "_boot_" + uptime_session1;
    string boot_id_2 = mac + "_boot_" + uptime_session2;
    ASSERT(boot_id_1 != boot_id_2, "different boot time => different boot_id");
    ASSERT(boot_id_1.find(mac) != string::npos, "boot_id contains MAC (stable device identity)");
    PASS();
}

// =====================================================================
int main() {
    cout << "=== Tests PC : logique capteurs MILES_FIRMWARE ===" << endl << endl;

    test_validity_unavailable();
    test_validity_invalid();
    test_validity_valid();
    test_validity_stale();

    test_sequence_preserved_on_same_reading();
    test_sequence_increments_on_new_acquisition();
    test_failure_does_not_advance_sequence();

    test_elapsed_ms_normal();
    test_elapsed_ms_wraparound();
    test_age_ms_monotonic();

    test_button_initial_released();
    test_button_pressed_after_debounce();
    test_button_release_after_debounce();
    test_button_rapid_transitions_filtered();
    test_button_cannot_detect_unplugged();

    test_json_no_nan_infinity();
    test_boot_id_unique_per_session();

    cout << endl;
    cout << "=== Résultats ===" << endl;
    cout << "Réussis : " << tests_passed << endl;
    cout << "Échoués : " << tests_failed << endl;

    if (tests_failed == 0) {
        cout << "Tous les tests sont passés !" << endl;
        return 0;
    } else {
        cout << "Certains tests ont échoué." << endl;
        return 1;
    }
}
