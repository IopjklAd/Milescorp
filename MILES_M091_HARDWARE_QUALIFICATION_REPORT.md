# MILES — Qualification matérielle M091

12 décembre 2026 · Branche `feature/miles-firmware-v0.1.0` · ESP32 classique · `0.1.0-dev.1`

## Verdict

**PARTIAL.** Le matériel et le build privé ont été vérifiés. Le téléversement complet est bloqué avant la validation de l’image applicative.

La mission part du commit M090 `caae4401d12706dac018594e8114be2d6d219b28`, confirmé sur la branche locale et sur GitHub avant les travaux. Le firmware compilé correspond aux sources M090. Les 335 vérifications logicielles de référence restent celles de M090. Les huit contrôles locaux exécutés dans M091 portent sur les nouveaux scripts avec données synthétiques.

## Matériel et compilation privée

L’ESP32 classique a été identifié sur COM6 comme **ESP32-D0WD-V3, révision 3.1**, avec quartz de 40 MHz et mémoire flash détectée de 4 Mo. Le pont USB-UART CP210x utilise le pilote Silicon Laboratories 11.6.0.420. Le poste disposait d’une interface IPv4 avec passerelle. Cette dernière observation concerne le poste Windows.

Les premières sondes série n’ont pas identifié la puce en mode normal. La mise en mode BOOT effectuée par l’utilisateur a permis la lecture du modèle. L’utilisateur a confirmé que le bouton et le VL53L3CX étaient déconnectés et a autorisé le téléversement après identification. Il a choisi la deuxième configuration proposée. Cette configuration est restée dans le dossier local hors dépôt.

Arduino CLI 1.6.0 et le core ESP32 4.0.0 ont produit un build propre, code 0. Le binaire de 1 085 824 octets occupe 1 085 663 / 1 310 720 octets de Flash et 61 684 / 327 680 octets de RAM statique. Les deux partitions d’application disposent chacune de 1 310 720 octets. L’empreinte SHA-256 du binaire privé a été contrôlée localement avant l’écriture.

## Téléversement et démarrage

La première tentative a vérifié le bootloader, les partitions et les données de sélection OTA. L’écriture de l’application a été interrompue (esptool, code 2). Un premier essai de reprise a échoué avant l’écriture en raison de la reconnexion au bootloader. L’application reste à téléverser. Une nouvelle mise en mode BOOT a été demandée. Aucun transfert n’a démarré lors de cette tentative de reprise.

Le démarrage du firmware M091 et les journaux série de l’application restent à vérifier.

## Contrôles sur la carte

| Phase | Résultat observé |
| --- | --- |
| C · Wi-Fi, routes et état sans capteurs | Non exécutée. Présence de la carte sur le Wi-Fi et IPv4 du firmware non établies. |
| D · Bouton | Non exécutée. Le bouton était déconnecté à la demande du test sans capteurs. |
| E · VL53L3CX | Non exécutée. Le VL53L3CX était déconnecté. Aucune mesure, aucun statut ST ni distance de référence observés. |
| F · Reprise et stabilité | Non exécutée. Les essais de reprise et l’observation de stabilité sur 30 minutes restent à réaliser. |

Aucune requête HTTP réelle ni latence mesurée. Tests synthétiques du nouveau banc · 8 réussis, 0 échec. Contrôles fonctionnels matériels · 0 réussi, 0 échoué, aucun exécuté. Transfert de l’image applicative · 1 échec, et 1 tentative de reprise stoppée au précontrôle.

## Défauts, corrections et limites

La liaison série s’est interrompue pendant l’opération d’écriture de l’application. La cause exacte est indéterminée. La prochaine intervention doit reprendre l’image applicative à son adresse de partition après passage en mode BOOT. Aucun changement fonctionnel du firmware n’a été apporté.

Le risque de transmission I²C partielle reste ouvert. La reproductibilité binaire n’a pas été étudiée dans M091. La portée du verdict porte uniquement sur les observations ci-dessus.

[Preuves expurgées](MILES_M091_EVIDENCE.md) · [Scripts réutilisables](hardware/packages/esp32-classic/hardware_qualification/README.md) · [Rapport M090](MILES_M090_PUBLICATION_REPORT.md)
