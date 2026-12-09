/*
 * MILES_FIRMWARE — Tests PC : helpers JSON
 * ========================================
 *
 * Tests exécutables sur PC (g++) pour valider jsonEscape() et isValidJSON()
 * sans matériel ESP32.
 *
 * Compilation : g++ -I tests -o test_json_helpers test_json_helpers.cpp json_helpers.cpp
 * Exécution   : ./test_json_helpers
 */

#include <iostream>
#include "Arduino.h"  // Stub pour tests PC (dans tests/)
#include "../json_helpers.h"
#include "../json_helpers.cpp"

int tests_passed = 0;
int tests_failed = 0;

#define TEST(name) std::cout << "TEST: " << name << "... ";
#define PASS() { std::cout << "PASS" << std::endl; tests_passed++; }
#define FAIL(msg) { std::cout << "FAIL: " << msg << std::endl; tests_failed++; }
#define ASSERT(cond, msg) if (!(cond)) { FAIL(msg); return; }

void test_jsonEscape_simple() {
    TEST("jsonEscape simple");
    String s = jsonEscape(String("hello"));
    ASSERT(s == String("hello"), "hello != hello");
    PASS();
}

void test_jsonEscape_quotes() {
    TEST("jsonEscape quotes");
    String s = jsonEscape(String("he\"llo"));
    ASSERT(s == String("he\\\"llo"), "quotes not escaped");
    PASS();
}

void test_jsonEscape_backslash() {
    TEST("jsonEscape backslash");
    String s = jsonEscape(String("he\\llo"));
    ASSERT(s == String("he\\\\llo"), "backslash not escaped");
    PASS();
}

void test_jsonEscape_newline() {
    TEST("jsonEscape newline");
    String s = jsonEscape(String("he\nllo"));
    ASSERT(s == String("he\\nllo"), "newline not escaped");
    PASS();
}

void test_jsonEscape_control() {
    TEST("jsonEscape control char");
    String s = jsonEscape(String("he\bllo"));
    ASSERT(s == String("he\\bllo"), "backspace not escaped");
    PASS();
}

void test_isValidJSON_empty() {
    TEST("isValidJSON empty");
    ASSERT(!isValidJSON(String("")), "empty should be invalid");
    PASS();
}

void test_isValidJSON_simple() {
    TEST("isValidJSON simple object");
    ASSERT(isValidJSON(String("{}")), "{} should be valid");
    PASS();
}

void test_isValidJSON_with_content() {
    TEST("isValidJSON with content");
    ASSERT(isValidJSON(String("{\"key\":\"value\"}")), "object with content should be valid");
    PASS();
}

void test_isValidJSON_unclosed() {
    TEST("isValidJSON unclosed brace");
    ASSERT(!isValidJSON(String("{\"key\":\"value\"")), "unclosed should be invalid");
    PASS();
}

void test_isValidJSON_control_in_string() {
    TEST("isValidJSON control char in string");
    ASSERT(!isValidJSON(String("{\"key\":\"va\u0001lue\"}")), "control char in string should be invalid");
    PASS();
}

void test_isValidJSON_trailing_content() {
    TEST("isValidJSON trailing content after object");
    // Contenu non-whitespace après l'accolade fermante doit être rejeté
    ASSERT(!isValidJSON(String("{}extra")), "trailing content should be invalid");
    ASSERT(!isValidJSON(String("{} []")), "trailing array should be invalid");
    ASSERT(!isValidJSON(String("{} \"str\"")), "trailing string should be invalid");
    PASS();
}

void test_isValidJSON_trailing_whitespace_ok() {
    TEST("isValidJSON trailing whitespace OK");
    // Du whitespace après l'accolade fermante est autorisé
    ASSERT(isValidJSON(String("{}   ")), "trailing spaces should be valid");
    ASSERT(isValidJSON(String("{}\n")), "trailing newline should be valid");
    ASSERT(isValidJSON(String("\t{}\r\n")), "leading/trailing whitespace should be valid");
    PASS();
}

void test_isValidJSON_nested_object() {
    TEST("isValidJSON nested object");
    ASSERT(isValidJSON(String("{\"a\":{\"b\":1}}")), "nested object should be valid");
    PASS();
}

void test_isValidJSON_unclosed_nested() {
    TEST("isValidJSON unclosed nested object");
    ASSERT(!isValidJSON(String("{\"a\":{\"b\":1}")), "unclosed nested should be invalid");
    PASS();
}

void test_isValidJSON_bad_comma() {
    TEST("isValidJSON bad comma");
    ASSERT(!isValidJSON(String("{\"a\":1,,}")), "double comma should be invalid");
    PASS();
}

void test_isValidJSON_control_after_brace() {
    TEST("isValidJSON control char outside string");
    // Caractère de contrôle entre accolades (hors chaîne)
    ASSERT(!isValidJSON(String("{\u0001}")), "control char outside string should be invalid");
    PASS();
}

int main() {
    std::cout << "=== Tests PC : helpers JSON ===" << std::endl << std::endl;

    test_jsonEscape_simple();
    test_jsonEscape_quotes();
    test_jsonEscape_backslash();
    test_jsonEscape_newline();
    test_jsonEscape_control();
    test_isValidJSON_empty();
    test_isValidJSON_simple();
    test_isValidJSON_with_content();
    test_isValidJSON_unclosed();
    test_isValidJSON_control_in_string();
    test_isValidJSON_trailing_content();
    test_isValidJSON_trailing_whitespace_ok();
    test_isValidJSON_nested_object();
    test_isValidJSON_unclosed_nested();
    test_isValidJSON_bad_comma();
    test_isValidJSON_control_after_brace();

    std::cout << std::endl;
    std::cout << "=== Résultats ===" << std::endl;
    std::cout << "Réussis : " << tests_passed << std::endl;
    std::cout << "Échoués : " << tests_failed << std::endl;

    if (tests_failed == 0) {
        std::cout << "Tous les tests sont passés !" << std::endl;
        return 0;
    } else {
        std::cout << "Certains tests ont échoué." << std::endl;
        return 1;
    }
}