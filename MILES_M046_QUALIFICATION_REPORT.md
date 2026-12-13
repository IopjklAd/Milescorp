# M046 · Qualification hors ligne du connecteur ESP32–API PC

**PASS sur le périmètre hors ligne** · 13 décembre 2026 · Branche `feature/miles-api-v0.2.0-sensors`

[Preuves et reproduction](MILES_M046_EVIDENCE.md) · [Configuration et contrat](MILES_API/M046_CONNECTOR.md) · [Migration](MILES_API/M046_MIGRATION.md) · [Suivi](docs/coordination/M046.md)

## Décision

Les 325 vérifications historiques et les 103 tests complémentaires passent sur une copie propre du code destiné à la publication. Le connecteur reste désactivé par défaut. La qualification physique du firmware M091.3 demeure PARTIAL. Aucun essai avec une carte, aucune mesure métrologique et aucun déploiement Debian pendant M046.

## Audit et solution retenue

L’API de départ `3eb111d` proposait des fournisseurs extensibles, mais le fournisseur capteurs par défaut restait indisponible. Les modèles historiques ne représentaient pas complètement la distance et l’entrée binaire de M091.3. SQLite v2 exigeait une valeur pour chaque lecture et ne pouvait pas identifier un échantillon à travers un redémarrage ou un débordement. Le moniteur de connectivité existant ne faisait pas cette ingestion.

1. Le [fournisseur](MILES_API/app/providers/esp32.py) interroge uniquement la route capteurs de la carte choisie. Le [décodeur](MILES_API/app/models/esp32_sensors.py) vérifie la trame complète avant toute écriture. Les erreurs ne déclenchent aucune simulation.
2. La [persistance](MILES_API/app/services/esp_store.py) sérialise les transactions, distingue démarrages, époques et séquences, et sépare transitions et publications. Les tables v2 restent intactes. L’heure de réception UTC et l’estimation d’acquisition sont conservées séparément.
3. Le [service](MILES_API/app/services/esp_service.py) sépare vue courante, historique valide et statistiques par unité. Les [routes](MILES_API/app/routes/sensors.py) conservent leurs chemins et ajoutent le diagnostic du connecteur. La fraîcheur ne dépend pas des corrections de l’heure civile.
4. Le cycle de vie possède la tâche d’interrogation et ferme le client avant SQLite. Un seul sondage à la fois, temporisation bornée et retour automatique au rythme nominal. Les dépendances existantes suffisent.

## Résultats

| Campagne | Résultat | Durée |
|---|---:|---:|
| M043 sur la référence | 325/325 | 29,394 s |
| M043 sur le code final instrumenté | 325/325 | 37,157 s |
| M046 sur le code final instrumenté | 103/103 | 10,82 s |
| Endurance virtuelle incluse dans M046 | 6 000 publications, aucun doublon | 7,668 s |

Total final de **428 contrôles réussis, zéro échec**. Couverture combinée de l’application de 96,76 % des lignes et 92,68 % des branches. Débit du banc virtuel de 782,47 publications/s. Les p95 de décodage et d’écriture sont respectivement de 0,573 ms et 2,258 ms par trame double. Le [détail](MILES_M046_EVIDENCE.md) précise les conditions, les limites et les avertissements.

## Protection du périmètre

L’inscription préalable de TASK-M046 utilise un registre dédié. Les modifications préexistantes de la base locale, de HANDOFF et de TASKS sont exclues de l’index de publication et leurs empreintes sont conservées. Les autres travaux locaux sont hors périmètre. Aucun changement de la branche firmware, de la version stable, de l’ISO ou du chantier de Stan. Aucun identifiant réel requis par les tests. L’audit porte sur les fichiers de la mission et recherche les formats de secrets, affectations sensibles, chemins personnels, binaires et types de fichiers exclus. Cette recherche par motifs a des limites.

## Réserves et passage à M047

- HTTP local en clair, identité déclarative et absence de protection cryptographique contre le rejeu. Réserver les essais à un réseau maîtrisé. Une réponse gelée est périmée par horloge monotone pendant la vie du fournisseur. Une reprise à froid ne peut pas prouver l’âge réel d’une réponse rejouée.
- Le stockage croît avec les acquisitions. Prévoir rétention, sauvegardes et suivi des temps de requêtes sur grand historique. L’attente de verrou est bornée, la latence du support de stockage ne l’est pas. Les interruptions simulées et annulations transactionnelles ne couvrent pas les coupures électriques réelles.
- La fenêtre d’ordre des compteurs est limitée. Une ancienne identité de démarrage déjà retirée est refusée. La version filaire est verrouillée sur M091.3. Une évolution du contrat nécessite une revue.
- Les avertissements de dépendances et la couverture résiduelle sont détaillés dans les preuves. Compatibilité visée par bibliothèques portables, exécution mesurée uniquement sous Windows. Prévoir une répétition sur Debian 13.
- M047 peut démarrer après autorisation physique explicite, confirmation du firmware, carte et réseau dédiés, configuration locale de l’identité, base temporaire sauvegardée et processus unique. Vérifier la concordance des trames, du stockage et des routes sur matériel, les coupures et redémarrages et l’endurance réelle. Prévoir des distances mesurées avec une référence fiable avant toute conclusion sur l’exactitude du VL53L3CX.
