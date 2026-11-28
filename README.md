# logwatch

Outil en ligne de commande qui lit un log nginx, calcule la santé du site
(volume, erreurs, top IP/routes, latences), détecte les minutes en pic d'erreurs
5xx et peut prévenir l'astreinte par webhook.

> Projet en cours — voir [docs/conception.md](docs/conception.md) pour la conception.

## Installation

Prérequis : Python 3.14.

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

## Organisation du code

| Fichier | Rôle |
|---|---|
| `generate_logs.py` | fabrique les données de test `data/incident.log` (pic à 02:07) et `data/calme.log` |
| `logparser.py` | lit le log ligne par ligne et découpe chaque ligne avec une regex |
| `config_cli.py` | options de la ligne de commande et configuration JSON |
| `logstats.py` | calcule les indicateurs et détecte les pics |
| `report.py` | produit le rapport JSON ou texte et le code de sortie |
| `webhook.py` | envoie l'alerte à l'astreinte par webhook (uniquement avec `--alert` et s'il y a un pic) |
| `.github/workflows/pipeline.yml` | pipeline CI : fait les tests à chaque push
| `logwatch.py` | point d'entrée : relie tous les fichiers (`main()`) |

## Utilisation

```bash
python logwatch.py --help
python logwatch.py data/incident.log --top 3
python logwatch.py data/incident.log --config config.example.json --format json --output reports/incident.json
```

Exemple de sortie (`python logwatch.py data/incident.log --top 3`) :

```
logwatch - data/incident.log
Lignes valides : 8435
Lignes invalides : 19
Taux 5xx : 0.015
Taux 4xx : 0.0
Latence moyenne : 0.401 s
Latence p95 : 0.289 s
Latence max : 29.771 s
Top IP :
  192.0.2.1 : 1864
  198.51.100.3 : 256
  198.51.100.4 : 253
Top routes :
  /api/orders : 2293
  /produits : 2283
  / : 1550
Pics :
  20/Nov/2026:02:07 : taux 5xx 0.336
Code de sortie : 1
```

Rapport JSON d'exemple produit sur les données de test :
[reports/exemple_incident.json](reports/exemple_incident.json).

Avec l'alerte (serveur simulé du fil rouge) :

```bash
export LOGWATCH_WEBHOOK_URL="http://127.0.0.1:8000/webhook"
python logwatch.py data/incident.log --alert
```

Pour régénérer les données de test :

```bash
python generate_logs.py
```

## Configuration

Copier `config.example.json` en `logwatch.json` pour l'utiliser par défaut
(`logwatch.json` est ignoré par git). Sans fichier, les valeurs par défaut s'appliquent.

## Variables d'environnement

| Variable | Rôle |
|---|---|
| `LOGWATCH_WEBHOOK_URL` | URL du webhook d'alerte (obligatoire avec `--alert`, jamais commitée) |

Elle se définit directement dans le terminal, avant de lancer l'outil (valable pour le terminal en cours) :

```bash
export LOGWATCH_WEBHOOK_URL="https://..."          # Linux / macOS
$env:LOGWATCH_WEBHOOK_URL = "https://..."          # PowerShell
```


## Codes de sortie

| Code | Signification |
|---|---|
| 0 | aucun pic |
| 1 | au moins une minute en pic |
| 2 | fichier absent/illisible, aucune ligne valide, config invalide, `--alert` sans variable d'environnement |

## Répartition du travail

| Hugo | Christopher |
|---|---|
| Générateur et données de test (`generate_logs.py`) | Regex et parsing des lignes (`logparser.py`) |
| Calcul des indicateurs et des pics (`logstats.py`) | Config JSON, validation, CLI argparse, logging (`config_cli.py`) |
| Rapport JSON/texte et codes de sortie (`report.py`) | Webhook pour l'envoi d'alerte à l'astreinte (`webhook.py`) |
| Point d'entrée `main()` (`logwatch.py`) | |
| Pipeline CI pour faire tous les tests demandés à chaque push (`.github/workflows/pipeline.yml)
| _à répartir : extension « incidents »_ | |

Ensemble : README, `docs/conception.md`, revue croisée du code, préparation de la soutenance.

## Extensions

- **Incidents** : les minutes en pic qui se suivent sont regroupées en un incident
  (`from`, `to`, `max_rate_5xx`), dans la clé `incidents` du rapport.

## Limites

- Un seul format de log : nginx combined suivi de `$request_time`.
- Toutes les latences sont gardées en mémoire pour le p95.
- Les minutes sont des chaînes : pas de gestion des fuseaux horaires.
- Une minute avec moins de `min_requests` requêtes n'est jamais un pic.
- Pas de logs rotés ou compressés, pas de nouvelle tentative du webhook.

Détail dans [docs/conception.md](docs/conception.md#8-limites-connues).
