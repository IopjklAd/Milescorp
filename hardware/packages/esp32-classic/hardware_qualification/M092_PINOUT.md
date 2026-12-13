# M092 · Brochage ESP32 classique

**Plan logique vérifié, montage physique en attente de confirmation.** Ne rien raccorder sur la seule foi de ce tableau. La puce identifiée en M091 est une ESP32-D0WD-V3 révision 3.1. La référence du module et celle de sa carte porteuse restent à relever. La cible de compilation est `esp32:esp32:esp32`. Ce plan ne s’applique pas au S3.

| Fonction | GPIO | Configuration prévue | Condition de validation |
|---|---:|---|---|
| Distance SDA | 22 | I²C, 100 kHz | Garder le câblage M091.3 et vérifier les résistances de tirage vers 3,3 V |
| Distance SCL | 21 | I²C, adresse 0x29 | Affectation explicite, inverse des valeurs Arduino usuelles |
| Distance XSHUT | 16 | Sortie active basse | Confirmer la broche du module et l’absence de PSRAM utilisant GPIO16 |
| Bouton | 5 | Contact vers la masse, tirage interne haut | Laisser relâché au démarrage, broche de strapping |
| PIR | 27 | Entrée numérique active haute | Confirmer la variante Grove, la tension de sortie et le repérage SIG |
| IR Grove 101020026 | 4 | SIG, RMT TX à 38 kHz, repos bas | Vérifier le modèle, la polarité et l’alimentation avant l’essai |
| LED | 13 | Sortie active haute | Uniquement LED externe avec résistance série adaptée (330 Ω prévue) ou module actif haut confirmé. JTAG non utilisé |

Les sept GPIO sont distincts et le compilateur vérifie l’unicité. GPIO27 est utilisé en numérique, sans conversion ADC2. Le bus I²C, la liaison série et le périphérique RMT sont séparés. Un bloc RMT suffit aux 34 symboles. Aucun canal LEDC ni second pilote IR n’est attaché. GPIO13 est aussi une broche JTAG. GPIO16 peut être réservé sur d’autres modules. Vérifier la sérigraphie GPIO et le schéma de la carte, sans déduire le numéro d’après la position physique.

## Vérifications préalables

- Relever les références de la carte, du PIR et de la LED. La continuité mentionne le DFRobot Fermion SEN0378 et le Grove 101020026. Confirmer les deux références et les connecteurs réellement présents. Un composant nu peut avoir des limites différentes du module.
- Débrancher USB et toute autre alimentation avant le moindre changement de câblage. Vérifier masse commune, polarités, résistance et capacité du régulateur, notamment pendant les pointes Wi-Fi et IR. Ne jamais injecter de 5 V sur les GPIO. Prévoir des niveaux logiques 3,3 V, sans alimentation improvisée.
- La documentation indique 3,3 à 5 V pour le SEN0378 et 3,3 ou 5 V pour l’émetteur Grove. Les deux familles PIR ci-dessous annoncent 3 à 5 V. Ces plages d’alimentation ne garantissent pas la tension SIG d’un module inconnu. Retenir une alimentation 3,3 V seulement après confirmation de la variante et du budget en courant.
- Le PIR Grove Motion standard peut maintenir sa sortie 1 à 25 s. La garde de 60 s au démarrage et le filtre de 30 ms sont des choix logiciels à confronter à la variante installée. Une entrée numérique flottante ne permet pas de reconnaître de manière fiable un débranchement. Ne pas exploiter les lectures d’un profil avec PIR déclaré présent mais absent.
- Pour toute incertitude sur une référence, une alimentation ou la fonction d’une broche, garder le montage hors tension. Aucun essai IR avant identification d’un appareil de l’opérateur et d’une commande bénigne connue.

## Documentation constructeur consultée

[Espressif, GPIO ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html) · [Fiche ESP32, strapping](https://documentation.espressif.com/esp32_datasheet_en.pdf) · [DFRobot SEN0378](https://wiki.dfrobot.com/sen0378/) · [Grove PIR Motion](https://wiki.seeedstudio.com/Grove-PIR_Motion_Sensor/) · [Grove Digital PIR](https://wiki.seeedstudio.com/Grove-Digital-PIR-Sensor/) · [Grove Infrared Emitter](https://wiki.seeedstudio.com/Grove-Infrared_Emitter/) · [Références Seeed](https://www.seeedstudio.com/blog/compatibility-list/) · [RMT Arduino](https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/rmt.html) · [Polarité RMT ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/rmt.html)
