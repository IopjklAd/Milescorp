# Qualification matérielle ESP32 classique

Utiliser la carte du projet identifiée avant toute intervention. L’autorisation de téléversement et les observations concernant les branchements sont consignées séparément des résultats d’outil.

## Build avec configuration locale

~~~powershell
.\build_private.ps1 -WifiConfig '<en-tête Wi-Fi local>' -PrivateOutputRoot '<dossier local hors dépôt>'
~~~

Le script prépare un sketch isolé pour `esp32:esp32:esp32`, active `MILES_USE_WIFI_CONFIG` et vérifie que l’image applicative tient dans les deux partitions OTA. Le dossier hors dépôt contient le fichier de configuration et un binaire qui incorpore les identifiants. Le garder local. Les diagnostics susceptibles de reprendre des lignes de l’en-tête restent en mémoire. Le script effectue exclusivement une compilation.

## Observation du démarrage sur le port série

```powershell
.\observe_boot.ps1 -Port <COM-confirmé> -Seconds 20
```

Le script écoute à 115200 bauds et compte les signatures de démarrage. Il ne restitue pas les lignes UART brutes. Vérifier la disponibilité du port série avant de l’utiliser.

## M092

Le collecteur cible le contrat 1.1 uniquement. Voir [le contrat](M092_HTTP.md) et [le brochage conditionnel](M092_PINOUT.md). Une réponse HTTP conforme peut contenir un capteur indisponible. Examiner les états, les publications distinctes, les répétitions et le compteur de redémarrages avant tout verdict. Les traces restent locales.

## Mesures HTTP

~~~powershell
python -B check_http.py <IPv4-confirmée> --distance-absent
python -B check_http.py <IPv4-confirmée> --seconds 1800 --interval 10
python -B check_http.py <IPv4-confirmée> --sensor-only --seconds 30 --interval 0.1 --trace <fichier-local-neuf>
~~~

Le premier appel interroge les neuf routes M092. Le deuxième mesure la stabilité et les latences HTTP client de bout en bout sur 30 minutes. Le troisième échantillonne la télémétrie pendant une intervention physique convenue. La trace contient des observations et des horodatages relatifs. Les résultats agrégés excluent les adresses, les identifiants de périphérique et de démarrage et le contenu brut des réponses.

Consigner séparément les changements d’état provoqués et les références physiques mesurées. Pour le bouton déconnecté, le pull-up peut donner un état au repos valide. La comparaison avec un appui réel exige une observation physique. Pour la distance, le script vérifie le contrat logiciel et le statut ST. L’écart par rapport à une référence se calcule à partir d’une distance mesurée sur le banc. Les propriétés électriques et la récupération après reconnexion se vérifient par une campagne matérielle distincte.

## Contrôle hors matériel

~~~powershell
python -B -m unittest -v
~~~

Les fixtures vérifient le parseur et le contrat du script avec des données synthétiques.
