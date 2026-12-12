# MILES — Preuves M091 expurgées

12 décembre 2026 · ESP32 classique · M091

| Contrôle | Observation |
| --- | --- |
| Référence logicielle | Branche `feature/miles-firmware-v0.1.0` et commit de départ `caae4401d12706dac018594e8114be2d6d219b28` confirmés localement et sur GitHub. Les 97 fichiers du sketch hors configuration privée correspondaient aux sources M090. |
| Hôte et transport USB | Windows, CP210x sur COM6, pilote Silicon Laboratories 11.6.0.420. Présence d’une IPv4 et d’une passerelle sur l’hôte. |
| Lecture de la puce | esptool 5.3.1, deux tentatives initiales sans identification. Après passage manuel en BOOT, lecture réussie (code 0) de `ESP32-D0WD-V3` révision 3.1, quartz de 40 MHz. Lecture distincte de la capacité physique, 4 Mo (code 0). |
| Build local | Arduino CLI 1.6.0, core 4.0.0, `esp32:esp32:esp32`, code 0. Flash 1 085 663 / 1 310 720 octets. RAM statique 61 684 / 327 680 octets. Image applicative de 1 085 824 octets. Partitions app0 et app1 de 1 310 720 octets chacune. |
| Intégrité de l’image | SHA-256 contrôlé localement sur la copie applicative destinée à l’écriture. L’empreinte et le binaire du build privé sont conservés localement. |
| Écriture | esptool, code 2 et trois images vérifiées sur quatre. L’image applicative n’a pas été vérifiée. Le précontrôle de la reprise s’est arrêté avant une nouvelle écriture, code 2. |
| Scripts | Huit tests synthétiques du contrôleur HTTP réussis. Syntaxe PowerShell contrôlée pour les deux scripts. |
| Mesures réelles | Démarrage M091, Wi-Fi, routes HTTP, latences et observations des capteurs non établis. La campagne de 30 minutes reste à réaliser. |

Les identifiants réseau et matériels, les journaux UART bruts et les fichiers du build privé sont exclus de ce document. Les tests synthétiques utilisent des fixtures et ne constituent pas une observation du matériel.

[Rapport M091](MILES_M091_HARDWARE_QUALIFICATION_REPORT.md) · [Référence logicielle M090](MILES_QUALIFICATION_EVIDENCE.md)
