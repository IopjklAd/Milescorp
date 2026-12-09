/*
 * MILES_FIRMWARE — Stub Arduino.h pour tests PC
 * =============================================
 *
 * Ce fichier est un stub minimaliste permettant de compiler et exécuter
 * les tests PC sans matériel ESP32 ni Arduino Core installé.
 *
 * Il définit uniquement la classe String et les fonctions nécessaires
 * aux tests de json_helpers.
 */

#ifndef MILES_TEST_ARDUINO_STUB_H
#define MILES_TEST_ARDUINO_STUB_H

#include <string>
#include <cstring>

// Macro F() : sur ESP32, F("texte") place le texte en mémoire flash.
// Sur PC, on retourne simplement la chaîne.
#define F(x) (x)

class String {
public:
    std::string s;

    String() {}
    String(const char* c) : s(c ? c : "") {}
    String(const std::string& c) : s(c) {}

    String& operator+=(const char* c) { if (c) s += c; return *this; }
    String& operator+=(const String& o) { s += o.s; return *this; }
    String& operator+=(char c) { s += c; return *this; }

    size_t length() const { return s.length(); }
    char operator[](size_t i) const { return s[i]; }

    String substring(size_t start, size_t end = (size_t)-1) const {
        if (start >= s.length()) return String("");
        if (end == (size_t)-1 || end > s.length()) end = s.length();
        return String(s.substr(start, end - start));
    }

    String trim() const {
        size_t a = s.find_first_not_of(" \t\r\n");
        if (a == std::string::npos) return String("");
        size_t b = s.find_last_not_of(" \t\r\n");
        return String(s.substr(a, b - a + 1));
    }

    bool isEmpty() const { return s.empty(); }

    // Trim en place (semantique ESP32 Arduino Core : void, modification in place).
    void trim() {
        size_t a = s.find_first_not_of(" \t\r\n");
        if (a == std::string::npos) { s.clear(); return; }
        size_t b = s.find_last_not_of(" \t\r\n");
        s = s.substr(a, b - a + 1);
    }

    operator const char*() const { return s.c_str(); }

    bool operator==(const String& o) const { return s == o.s; }
    bool operator!=(const String& o) const { return s != o.s; }

    void reserve(size_t n) { s.reserve(n); }
};

#endif // MILES_TEST_ARDUINO_STUB_H