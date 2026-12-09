/*
 * MILES_FIRMWARE — Helpers JSON
 * =============================
 *
 * Fonctions utilitaires pour la génération et la validation JSON.
 * Aucune dépendance externe : manipulation de chaînes uniquement.
 */

#ifndef MILES_JSON_HELPERS_H
#define MILES_JSON_HELPERS_H

#include "Arduino.h"

// Échappe une chaîne pour l'inclure dans un JSON (guillemets, backslash, etc.)
String jsonEscape(const String& s);

// Validation basique de syntaxe JSON (objet uniquement).
// Vérifie : accolades équilibrées, chaînes correctement fermées,
// pas de caractères de contrôle non échappés dans les chaînes.
bool isValidJSON(const String& s);

// Constantes de taille : MAX_JSON_BODY est défini dans hardware_config.h

#endif // MILES_JSON_HELPERS_H