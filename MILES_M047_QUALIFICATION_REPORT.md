# M047 · Qualification physique de la chaîne MILES

19 décembre 2026 · Codex · **PARTIAL** · [Preuves détaillées](MILES_M047_EVIDENCE.md) · [Intégration](MILES_M047_INTEGRATION.md)

L’ESP32 classique a transmis simultanément les mesures des trois capteurs à l’API v0.2.0 sous Windows. Les historiques, les statistiques et les dernières valeurs contrôlées concordent avec la base SQLite isolée. L’exhaustivité des appuis reste incertaine et une acquisition a expiré pendant l’endurance. Aucune anomalie justifiant une correction de l’API n’a été démontrée.

## Résultats par fonction

| Fonction | Observation |
|---|---|
| Régression logicielle | 475/475 sur la référence M046.1. Les tests virtuels sont séparés des données physiques. |
| Identification | Identité attendue retrouvée, 0.1.0-dev.2 et contrat 1.1. Diagnostic compatible M092-Q. Aucun téléversement ni lecture de flash. |
| VL53L3CX | Initialement absent pendant la préparation, puis données réelles disponibles. Cible déplacée. L’opérateur juge les distances courtes cohérentes. Aucun étalonnage effectué. |
| PIR P27 | Préchauffage correctement signalé, transitions 0/1 et retour au repos, métadonnées de changement conservées. Pas de comptage indépendant des mouvements. |
| Bouton P26 | Appuis et relâchements détectés. Trois gestes demandés et essai confirmé. La carte compte cinq cycles filtrés, deux cycles complets visibles dans les instantanés enregistrés. Le nombre exact de gestes n’a pas été recompté indépendamment. |
| IR et LED | Cinq soumissions IR, cinq fins locales et réception inconnue. Commande LED active et inactive visible. LED débranchée. Aucun test de réception TV ou d’éclairement physique dans M047. |
| Péremption | La même publication devient périmée sans valeur exploitable, puis la mesure suivante rétablit une valeur valide. |
| Coupure ciblée | Après blocage MAC, retour automatique sur le même démarrage. 38,333 s entre détection de perte et reprise observée. |
| Redémarrages | Deux relances du service Windows sur la même base. RESET matériel confirmé, nouvelle session reconnue, historiques préservés. |
| Intégrité | 3 390 publications réelles au final, aucune clé dupliquée, aucun enregistrement dans la table historique du simulateur. Intégrité SQLite correcte. |

## Endurance physique de 30 min 11,193 s

Du 19 décembre à 09 h 08 min 33 s UTC à 09 h 38 min 44 s UTC. Aucun changement de démarrage détecté pendant cette fenêtre. Les manipulations de robustesse précèdent cette période.

| Flux | Réussite | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|
| HTTP local, 14 routes | 5 733/5 733 (100 %) | 1,267 ms | 3,051 ms | 4,573 ms | 52,313 ms |
| Sonde directe ESP32 | 302/302 (100 %) | 146,839 ms | 302,467 ms | 691,684 ms | 995,385 ms |
| Connecteur capteurs | 1 460/1 461 (99,93 %) | — | — | — | — |

Les deux premières séries sont des sondes distinctes. Les latences internes du connecteur ne sont pas instrumentées. Un timeout a entraîné 2,063 s entre les événements de perte et de retour. Une consultation de disponibilité sur 302 signalait les trois capteurs indisponibles. L’API a répondu correctement pendant cet incident.

- 4 380 observations de capteurs en ligne, dont 2 685 publications uniques et 1 695 répétitions écartées. Aucun doublon stocké.
- Âge à l’ingestion des publications uniques en ms, médiane 609, P95 1 191, P99 1 439, maximum 1 933. Le délai réseau complet n’est pas inclus dans cet âge fourni par la carte.
- 903 valeurs et états identiques sur 903 comparables après rapprochement final. Trois échantillons PIR sur 906 observations directes au total n’ont pas de ligne de même clé. Aucun remplacement par une valeur interpolée.
- CPU moyen du processus API de 1,506 % d’un cœur logique. Mémoire résidente Windows entre 2,86 et 69,61 Mio. La mesure inclut la supervision du processus. Le jeu résident peut être réduit par Windows.
- Base logique de 57 à 189 pages de 4 096 octets, soit +528 Kio. Les fichiers auxiliaires SQLite sont comptés séparément dans les preuves.

## Limites et suite

Le nombre de cycles remonté par le firmware est supérieur au nombre d’appuis demandés. L’écart existe déjà dans le diagnostic direct. Une lecture périodique du dernier état ne permet pas de reconstituer chaque front, surtout en présence de délais réseau. Les données ne permettent pas d’attribuer cet écart à l’anti-rebond, au câblage ou à la manipulation. Pour M093, comparer les transitions électriques, les compteurs filtrés et les séquences avec des appuis chronométrés, puis reprendre la LED et l’endurance matérielle.

Qualification limitée au banc Windows. Aucun changement du code API, du firmware, de Debian ou des fichiers de travail tiers. Les livrables sont documentaires. Le serveur temporaire a été arrêté et la base de qualification est restée locale.
