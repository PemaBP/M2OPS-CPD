# M2OPS-CPD — Plateforme de veille de presse

## Présentation du projet

M2OPS-CPD est un projet réalisé dans le cadre du module M2OPS. Son objectif est de construire une plateforme automatisée de veille de la presse nationale et régionale française.

La plateforme devra collecter les actualités, regrouper les articles par thèmes et produire chaque matin une édition permettant aux lecteurs d'identifier les principaux sujets abordés par la presse.

## État actuel — TD 2

- Collecte d'une première source RSS : Franceinfo.
- Extraction des métadonnées des articles.
- Export des articles au format JSON.
- Environnement de développement conteneurisé avec Docker Compose.
- Service PostgreSQL configuré.
- Tests unitaires avec Pytest.
- Analyse statique du code avec Ruff.
- Intégration continue avec GitHub Actions.
- Publication des images Docker dans GitHub Container Registry.

## Prérequis

- Git
- Docker et Docker Compose
- Python 3.11 ou supérieur pour les tests locaux

## Démarrage rapide

Cloner le dépôt :

```bash
git clone https://github.com/PemaBP/M2OPS-CPD.git
```

Lancer le projet :

```bash
cd M2OPS-CPD && ./bin/dev
```

Docker Compose construit l'application, démarre PostgreSQL et lance la collecte RSS.

Les articles collectés sont enregistrés dans le dossier `data/` au format JSON.

## Configuration locale

Une configuration par défaut est disponible dans Docker Compose.

Pour personnaliser la configuration :

```bash
cp .env.example .env
```

Les variables disponibles sont :

| Variable | Description |
|---|---|
| RSS_URL | Adresse du flux RSS à collecter |
| POSTGRES_PASSWORD | Mot de passe PostgreSQL local |

## Exécuter les tests

Créer un environnement virtuel Python :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Installer les dépendances :

```bash
python -m pip install -e ".[dev]"
```

Lancer les contrôles :

```bash
./bin/test
```

Ce script exécute Ruff et Pytest.

## Arrêter les conteneurs

```bash
docker compose down
```

## Architecture actuelle

```text
Flux RSS Franceinfo
        |
        v
Collecte et parsing Python
        |
        v
Export JSON dans data/

PostgreSQL : service disponible
pour les prochaines étapes du pipeline.
```

## Stack technique

| Composant | Technologie | État |
|---|---|---|
| Langage | Python | Opérationnel |
| Collecte | RSS / Atom, Feedparser | Première source opérationnelle |
| Requêtes HTTP | Requests | Retenu |
| Conteneurisation | Docker | Opérationnel |
| Infrastructure locale | Docker Compose | Opérationnel |
| Base de données | PostgreSQL 16 | Configurée |
| Tests | Pytest | Opérationnel |
| Lint | Ruff | Opérationnel |
| CI/CD | GitHub Actions | Opérationnel |
| Registre | GHCR | Opérationnel |
| Orchestration | Apache Airflow | Prévu |
| Stockage brut | Parquet | Prévu |
| Regroupement thématique | TF-IDF / BERTopic | À expérimenter |
| Supervision | Logs structurés, Prometheus, Grafana | Prévue |
| Infrastructure cible | Terraform / OpenTofu | À étudier |

## Intégration continue

GitHub Actions automatise les étapes suivantes :

1. Installation des dépendances.
2. Vérification du code avec Ruff.
3. Exécution des tests Pytest.
4. Construction de l'image Docker.
5. Publication dans GHCR après un push sur main.

Les images sont identifiées par un tag au format `YYYYMMDDHHMMSS-sha`.

## Image Docker

Registre :

```text
ghcr.io/pemabp/m2ops-cpd
```

Exemple d'image publiée :

```bash
docker pull ghcr.io/pemabp/m2ops-cpd:20261130092759-d808268
```

## Contribution

Les modifications sont réalisées sur des branches dédiées et intégrées dans main après une Pull Request et une revue.

Consulter le fichier `CONTRIBUTING.md` pour les conventions de développement.

## Contraintes du projet

- Publication quotidienne à 7 h.
- Articles datant de moins de 24 heures.
- Respect des conditions d'utilisation des éditeurs.
- Conservation limitée aux titres, extraits, liens et dates.
- Aucun stockage du texte intégral des articles.
- Aucune collecte de profils ou de commentaires.
- Budget initial nul.

## Documentation

- `docs/cadrage.md` : cadrage du projet.
- `docs/architecture.svg` : architecture cible.
- `docs/ci-cd.md` : stratégie CI/CD.
- `sources.csv` : catalogue des sources de presse.

## Architecture du projet

Le schéma suivant présente l'architecture cible du pipeline
de collecte et d'analyse de la presse.

![Architecture M2OPS-CPD](docs/architecture.svg)

La note de cadrage est disponible dans
[docs/cadrage.md](docs/cadrage.md).