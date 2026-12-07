#ifndef WIFI_CONFIG_EXAMPLE_H
#define WIFI_CONFIG_EXAMPLE_H

/*
 * Fichier d'exemple de configuration Wi-Fi pour MILES_WIFI_TEST.
 *
 * Copiez ce fichier vers wifi_config.h et remplacez les valeurs
 * par vos identifiants réels. Le fichier wifi_config.h est EXCLU
 * de Git (voir .gitignore) afin de ne jamais commettre de secrets.
 */

#ifndef WIFI_SSID
#define WIFI_SSID "VOTRE_SSID_ICI"
#endif

#ifndef WIFI_PASSWORD
#define WIFI_PASSWORD "VOTRE_MOT_DE_PASSE_ICI"
#endif

// Délai maximal de tentative de connexion (millisecondes)
// 30000 = 30 secondes
#ifndef WIFI_CONNECT_TIMEOUT_MS
#define WIFI_CONNECT_TIMEOUT_MS 30000
#endif

// Intervalle entre deux tentatives de reconnexion (millisecondes)
#ifndef WIFI_RECONNECT_INTERVAL_MS
#define WIFI_RECONNECT_INTERVAL_MS 10000
#endif

// Port du serveur HTTP embarqué
#ifndef WEB_SERVER_PORT
#define WEB_SERVER_PORT 80
#endif

#endif // WIFI_CONFIG_EXAMPLE_H
