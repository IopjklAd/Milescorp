# M048 · Déploiement et retour arrière

19 décembre 2026 · [Qualification](MILES_M048_QUALIFICATION_REPORT.md) · [Preuves](MILES_M048_EVIDENCE.md) · [Modèle systemd](deploy/m048/miles-api-m048.service.in)

## État vérifié le 19 décembre 2026

L’opérateur a installé le service permanent le 19 décembre. Contrôle SSH du même jour sur le PC Debian, unité `miles-api-m048.service` active et activée dans multi-user.target. Le démarrage automatique après redémarrage du PC reste à vérifier physiquement. Aucun redémarrage ni aucune réinstallation pendant la finalisation.

Le compte dynamique utilise une base permanente privée. Le service utilisateur de qualification est arrêté. Les commandes de préparation et d’installation ci-dessous documentent l’opération initiale. **Ne pas les relancer sur cette installation.** Pour un contrôle courant, utiliser la section de vérification. Pour toute vérification directe de SQLite, conserver les permissions en place et ouvrir la base en lecture seule sous authentification locale. [Résultats et permissions](MILES_M048_EVIDENCE.md#service-permanent).

## Séparation des installations

Le service de qualification dispose de son propre répertoire, de sa propre base et d’un port de boucle locale. Il n’utilise ni les services de Stan ni leurs configurations. Le modèle seul ne doit pas être activé tel quel. Son filtre IP est fermé au réseau de la carte tant que l’adresse privée vérifiée n’est pas ajoutée localement.

| Élément | Destination réservée |
|---|---|
| Unité | /etc/systemd/system/miles-api-m048.service |
| Application | /opt/miles-api-m048/app |
| Environnement Python | /opt/miles-api-m048/venv |
| Configuration locale | /etc/miles-api-m048/private.env |
| Données persistantes | /var/lib/miles-api-m048/qualification.db |
| Écoute | 127.0.0.1, port 18471 |

Le banc préalable utilise une unité utilisateur transitoire `miles-m048-bench` et une autre base privée `physical.db`. Le serveur permanent commence avec une base neuve. Ne jamais lancer les deux serveurs sur le même port.

## Préparation reproductible

1. Vérifier la clé d’hôte SSH avec une référence connue. Vérifier les services, les répertoires réservés, l’identité de carte, le port et les versions avant installation. Arrêter en cas de conflit. Ne pas importer de fichiers .env, données personnelles ou clés dans l’archive.
2. Depuis le dépôt, exporter les seuls fichiers suivis nécessaires. Conserver le répertoire tests voisin du répertoire MILES_API pour les 52 contrôles historiques.

```sh
git archive -o m048.tar 8fe0653b96df385b046f419bd0577076cbd74ea4 \
  'MILES_API/app/*.py' 'MILES_API/tests/*.py' MILES_API/tests/m046_1_replay.json \
  'MILES_API/scripts/*.py' 'MILES_API/requirements*.txt' MILES_API/migrate_0.2.0.py \
  tests/test_sensor_models.py
sha256sum m048.tar
```

3. Sur Debian, utiliser un répertoire privé neuf, vérifier l’empreinte obtenue avant extraction et travailler sans privilège. Les dépendances de production et de test utilisent des versions directes épinglées. Les scripts PowerShell de gestion Windows sont hors du chemin d’exécution Linux.

```sh
set -eu
umask 077
tar -xf m048.tar
python3 -m venv venv
venv/bin/python -m pip --isolated install --only-binary=:all: -r MILES_API/requirements-dev.txt
venv/bin/python -m pip check
venv/bin/python -m pip freeze > versions.txt
python3 -m venv --without-pip runtime
venv/bin/python -m pip --isolated --python runtime install --only-binary=:all: -r MILES_API/requirements.txt -c versions.txt
venv/bin/python -m pip --python runtime check
export MILES_DATABASE_PATH="$PWD/tests-only.db" MILES_ESP32_SENSORS_ENABLED=false
export ESP32_HOST=127.0.0.1 ESP32_PORT=1 PYTHONDONTWRITEBYTECODE=1
cd MILES_API
../venv/bin/python tests/qualification/run_qualification.py
../venv/bin/python -m pytest -q tests/test_m046.py
../venv/bin/python -m pytest -q tests/test_m046_1.py
```

4. Sur le banc, utiliser le connecteur réel avec ESP32_HOST et MILES_ESP32_DEVICE_ID vérifiés et stockés en privé. Réserver un fichier SQLite distinct. Tester à 7 s pour la péremption, relancer à 1 s pour la qualification, puis arrêter cette unité avant toute installation permanente.

## Installation administrative réservée au PC qualifié

Le paquet local de 631 fichiers regroupe le code de production et les dépendances d’exécution Python 3.13. L’installateur est lié à ce paquet exact. Les fichiers privés, les roues et les bases ne sont pas publiés. Vérifier les empreintes des fichiers locaux avant de leur confier des privilèges. Un paquet reconstruit nécessite son propre audit.

| Fichier du banc | SHA-256 |
|---|---|
| runtime.tar | `e3b89f972d330e5dbd459d6632ae2518dddcd46b86eb2aadb81ce861c82f8372` |
| miles-api-m048.service avant personnalisation | `7c40afc5ed7f2add11b35dd013d1b6f2210adf251c78233e4fd87c8db2b2002f` |
| install.py | `5bfc5cedf9fa7541f6895ad70f02939ffd2c771e306dda3eccc0610c87d5b38f` |

La commande de précontrôle est `/usr/bin/python3 -I -S install.py --check`. Dans le répertoire de préparation, après autorisation et authentification locale, la commande d’installation est `sudo /usr/bin/python3 -I -S install.py --install`. Elle refuse les destinations déjà occupées. Pour une autre machine, préparer et vérifier séparément les étapes suivantes.

- Créer un venv Python 3.13 sans pip sous le répertoire réservé et y déployer uniquement les dépendances de production vérifiées. Installer le code app en lecture seule pour le service. Conserver la propriété root des fichiers installés.
- Créer le répertoire de configuration root 0700 et le fichier privé root 0600. Il contient uniquement ESP32_HOST et MILES_ESP32_DEVICE_ID. Le filtre IP du modèle doit inclure, en plus de localhost, uniquement l’IPv4 privée de la carte avec préfixe /32. Le fichier d’unité personnalisé reste local. Prévoir une réservation DHCP ou une révision conjointe de la configuration et du filtre après vérification de tout changement d’adresse.
- Valider l’unité avec systemd-analyze verify. Recharger la configuration systemd et démarrer uniquement miles-api-m048. Vérifier une acquisition réelle en contrat 1.1 avant activation automatique. En cas d’échec de démarrage, désactiver l’unité et conserver le diagnostic. Une installation incomplète peut laisser des fichiers à examiner avant une nouvelle tentative.
- Limiter le service à 15 % d’un cœur, 256 Mio et 64 tâches avec un compte dynamique et un état privé 0700. Trois départs au maximum en cinq minutes et délai de relance de 15 s. Le plafond de 512 Mio concerne chaque fichier. Ce plafond ne remplace pas une politique de rétention. Le surveiller pour éviter l’arrêt des écritures. Aucune purge automatique.
- Ne pas créer de règle NAT, de relais, d’exposition LAN ou de tunnel. La boucle locale reste accessible aux processus locaux. Vérifier les éventuels mandataires existants avant toute exposition supplémentaire. Ne pas modifier le contrôleur A/B. Une bascule de partition pourrait ne pas conserver cette installation.

## Vérification et arrêt

```sh
systemctl is-active miles-api-m048.service
systemctl is-enabled miles-api-m048.service
systemctl show miles-api-m048.service -p DynamicUser -p MemoryMax -p CPUQuotaPerSecUSec -p TasksMax
ss -ltn 'sport = :18471'
curl -fsS http://127.0.0.1:18471/api/v1/sensors/availability
systemctl is-active miles.service miles-companion.service
```

Pour suspendre uniquement M048, utiliser `sudo systemctl stop miles-api-m048.service`. Pour reprendre, utiliser `sudo systemctl start miles-api-m048.service`. Pour annuler le lancement automatique et arrêter, utiliser `sudo systemctl disable --now miles-api-m048.service`.

## Retrait réversible

Après arrêt et désactivation, confirmer que le port est libre. En administrateur, archiver hors du dépôt l’unité personnalisée, la configuration et le dossier de données entier, WAL et SHM compris. Avec DynamicUser, vérifier le lien de /var/lib vers /var/lib/private avant toute intervention. Conserver les permissions privées. Déplacer en quarantaine uniquement le fichier d’unité de M048, son répertoire /opt et son répertoire /etc dédiés après contrôle de propriété. Exécuter `sudo systemctl daemon-reload` et vérifier que les services précédents sont toujours actifs. Aucune suppression de base ni modification de l’ISO. Pour restaurer, remettre les mêmes fichiers et propriétaires, vérifier la configuration et l’état conservé puis recharger systemd et relancer l’unité après accord.
