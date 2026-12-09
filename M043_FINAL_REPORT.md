# M-043 - Rapport final de qualification logicielle

## 1. Identification

- Projet : MILES_API
- Version candidate : 0.2.0
- Branche : feature/miles-api-v0.2.0-sensors
- Commit de reference : b985cde6e9aabd53425c6b991b663960555a6b7b
- Environnement qualifie : Windows, Python 3.14.7
- Statut : qualification logicielle reussie
- Publication : en attente

## 2. Resultats de qualification

| Campagne | Controles | Reussis |
|---|---:|---:|
| Simulateur | 45 | 45 |
| Ecritures SQLite | 30 | 30 |
| Routes API | 34 | 34 |
| Robustesse SQLite | 20 | 20 |
| Pytest | 52 | 52 |
| Communications ESP32 | 24 | 24 |
| Integrite des mesures | 22 | 22 |
| Coherence temporelle | 22 | 22 |
| Tests complementaires | 46 | 46 |
| Moteur endurance simule | 30 | 30 |
| TOTAL | 325 | 325 |

- Campagnes en echec : 0
- Code de sortie : 0
- Duree mesuree : 27.078 secondes

## 3. Derniere mesure de couverture applicative

- Perimetre : package app
- Controles lors de cette mesure : 295/295
- Couverture combinee : 95.02 %
- Instructions couvertes : 978/1019
- Branches couvertes : 186/206
- Objectif interne : 90 %, atteint
- Cette mesure precede les derniers changements de livraison.
- Le script endurance est qualifie separement.

## 4. Corrections techniques

### Lot A - Routes API

- Correction des imports et de l'injection des dependances.
- Suppression du double prefixe des routes capteurs.
- Pagination et validation des filtres temporels.
- Separation des statistiques par capteur, unite et origine.

### Lot B - Persistance SQLite

- Validation des mesures avant stockage.
- Transactions atomiques pour les ecritures SQLite.
- Protection contre les doublons exacts.
- Schema partage et migration idempotente.
- Activation du mode WAL et des cles etrangeres.
- Connexions distinctes par thread.

### Lot C - Communications ESP32

- Gestion des reponses JSON non conformes.
- Validation simulee des transitions de disponibilite.
- Verification du cycle de vie du moniteur.

### Lot D - Integrite des mesures

- Isolation des mesures simulees et reelles.
- Protection contre la falsification de provenance.
- Restauration des capteurs simules depuis SQLite.
- Resultat coherent apres validation de la transaction.
- Journalisation des erreurs de synchronisation du fournisseur.

### Lot E - Coherence temporelle

- Horodatages avec fuseau horaire obligatoire.
- Normalisation UTC.
- Refus des horodatages futurs dans le modele Sensor.
- Seuil de fraicheur harmonise a 300 secondes.
- Modernisation de la configuration Pydantic.

## 5. Endurance

Qualification du moteur avec horloge virtuelle :

- 20 minutes, intervalle 60 secondes : 21 mesures.
- 24 heures, intervalle 60 secondes : 1441 mesures.
- CSV : 14 colonnes, numerotation continue depuis zero.
- Protection des fichiers existants.
- Detection des retards et reprises de disponibilite HTTP.
- Conservation des mesures en cas d'interruption.

Aucun de ces essais ne constitue un test physique de 24 heures.

## 6. Limites et reserves

- Fournisseur physique des capteurs non qualifie.
- Capteurs physiques non valides de bout en bout.
- Compatibilite Debian 13 non demontree.
- Endurance physique de 20 minutes et 24 heures a effectuer.
- Dernier rapport Pytest : 93 avertissements de dependances.
- Les dependances directes sont epinglees.
- Les dependances transitives ne sont pas verrouillees.
- La base locale ne doit pas etre publiee avec ses donnees.
- La restauration du fournisseur simule ne recharge pas tout
  l'historique en memoire.
- La couverture ne garantit pas l'absence de defauts.

## 7. Reproduction

Depuis MILES_API sous Windows :

    .venv\Scripts\python.exe tests\qualification\run_qualification.py

Les campagnes utilisent des donnees temporaires et des
communications simulees.

## 8. Verdict

Qualification logicielle Windows : REUSSIE.

Livraison candidate v0.2.0 : preparation autorisee.

Qualification materielle et Debian : EN ATTENTE.

Publication Git : non effectuee.
