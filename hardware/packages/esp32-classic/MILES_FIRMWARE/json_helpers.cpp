/*
 * MILES_FIRMWARE — Implémentation des helpers JSON
 */

#include "json_helpers.h"

String jsonEscape(const String& s) {
  String out;
  out.reserve(s.length() + 8);
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    switch (c) {
      case '"':  out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      case '\b': out += "\\b"; break;
      case '\f': out += "\\f"; break;
      default:
        if ((unsigned char)c < 0x20) {
          char buf[8];
          snprintf(buf, sizeof(buf), "\\u%04x", c);
          out += buf;
        } else {
          out += c;
        }
    }
  }
  return out;
}

namespace {

const size_t MILES_JSON_MAX_DEPTH = 16;

inline bool jsonIsWs(char c) {
  return c == ' ' || c == '\t' || c == '\n' || c == '\r';
}

// Parse une chaîne JSON : commence par '"' ; retourne false si invalide.
bool jsonParseString(const String& s, size_t& i, size_t len) {
  if (i >= len) return false;
  if (s[i] != '"') return false;
  i++;
  while (i < len) {
    char c = s[i];
    if (c == '"') { i++; return true; }
    if ((unsigned char)c < 0x20) return false; // caractère de contrôle en dehors/ dans chaîne
    if (c == '\\') {
      if (i + 1 >= len) return false;
      char e = s[i + 1];
      if (e == 'u') {
        // \uXXXX : 4 chiffres hexadécimaux
        if (i + 5 >= len) return false;
        for (int k = 2; k < 6; k++) {
          char h = s[i + k];
          bool ok = (h >= '0' && h <= '9') || (h >= 'a' && h <= 'f') || (h >= 'A' && h <= 'F');
          if (!ok) return false;
        }
        i += 6;
        continue;
      }
      i += 2;
      continue;
    }
    i++;
  }
  return false; // chaîne non fermée
}

// Parse un nombre JSON : '-' chiffres [ '.' chiffres ] [ (e|E) ['+'|'-'] chiffres ]
bool jsonParseNumber(const String& s, size_t& i, size_t len) {
  size_t start = i;
  if (i < len && s[i] == '-') i++;
  size_t dstart = i;
  while (i < len && s[i] >= '0' && s[i] <= '9') i++;
  if (i == dstart) return false;
  if (i < len && s[i] == '.') {
    i++;
    size_t fstart = i;
    while (i < len && s[i] >= '0' && s[i] <= '9') i++;
    if (i == fstart) return false;
  }
  if (i < len && (s[i] == 'e' || s[i] == 'E')) {
    i++;
    if (i < len && (s[i] == '+' || s[i] == '-')) i++;
    size_t estart = i;
    while (i < len && s[i] >= '0' && s[i] <= '9') i++;
    if (i == estart) return false;
  }
  return i > start;
}

bool jsonParseValue(const String& s, size_t& i, size_t len, int depth);

// Parse un tableau JSON : '[' valeur (',' valeur)* ']' ( ',' ... non autorisé après ',' )
bool jsonParseArray(const String& s, size_t& i, size_t len, int depth) {
  if (depth > MILES_JSON_MAX_DEPTH) return false;
  i++; // consume '['
  while (i < len && jsonIsWs(s[i])) i++;
  if (i < len && s[i] == ']') { i++; return true; }
  while (true) {
    if (!jsonParseValue(s, i, len, depth + 1)) return false;
    while (i < len && jsonIsWs(s[i])) i++;
    if (i >= len) return false;
    if (s[i] == ']') { i++; return true; }
    if (s[i] != ',') return false;
    i++;
    while (i < len && jsonIsWs(s[i])) i++;
    if (i < len && s[i] == ']') return false; // virgule finale interdite
  }
}

// Parse un objet JSON : '{' ( chaine ':' valeur (',' chaine ':' valeur)* )? '}'
bool jsonParseObject(const String& s, size_t& i, size_t len, int depth) {
  if (depth > MILES_JSON_MAX_DEPTH) return false;
  i++; // consume '{'
  while (i < len && jsonIsWs(s[i])) i++;
  if (i < len && s[i] == '}') { i++; return true; }
  while (true) {
    if (!jsonParseString(s, i, len)) return false;
    while (i < len && jsonIsWs(s[i])) i++;
    if (i >= len || s[i] != ':') return false;
    i++;
    if (!jsonParseValue(s, i, len, depth + 1)) return false;
    while (i < len && jsonIsWs(s[i])) i++;
    if (i >= len) return false;
    if (s[i] == ',') {
      i++;
      while (i < len && jsonIsWs(s[i])) i++;
      if (i < len && s[i] == '}') return false; // virgule finale interdite
      continue;
    }
    if (s[i] == '}') { i++; return true; }
    return false;
  }
}

bool jsonParseValue(const String& s, size_t& i, size_t len, int depth) {
  if (i >= len) return false;
  char c = s[i];
  if (c == '{') return jsonParseObject(s, i, len, depth);
  if (c == '[') return jsonParseArray(s, i, len, depth);
  if (c == '"') return jsonParseString(s, i, len);
  if (c == 't') {
    if (i + 3 < len && s[i + 1] == 'r' && s[i + 2] == 'u' && s[i + 3] == 'e') { i += 4; return true; }
    return false;
  }
  if (c == 'f') {
    if (i + 4 < len && s[i + 1] == 'a' && s[i + 2] == 'l' && s[i + 3] == 's' && s[i + 4] == 'e') { i += 5; return true; }
    return false;
  }
  if (c == 'n') {
    if (i + 3 < len && s[i + 1] == 'u' && s[i + 2] == 'l' && s[i + 3] == 'l') { i += 4; return true; }
    return false;
  }
  if (c == '-' || (c >= '0' && c <= '9')) return jsonParseNumber(s, i, len);
  return false;
}

} // namespace

bool isValidJSON(const String& s) {
  String trimmed = s;
  trimmed.trim();
  size_t len = trimmed.length();
  if (len < 2) return false;
  if (trimmed[0] != '{' || trimmed[len - 1] != '}') return false;

  size_t i = 0;
  // Valeur attendue : l'objet racine (début '{' garanti).
  if (!jsonParseValue(trimmed, i, len, 0)) return false;
  while (i < len && jsonIsWs(trimmed[i])) i++;
  // Aucun contenu autorisé après l'accolade fermante (hors whitespace)
  if (i != len) return false;

  return true;
}
