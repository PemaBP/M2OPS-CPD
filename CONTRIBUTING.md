# Guide de contribution — M2OPS-CPD

## Organisation du dépôt

La branche `main` représente la version stable du projet.

Aucune modification ne doit être intégrée directement dans main sans passer par une Pull Request.

## Conventions de nommage des branches

| Préfixe | Utilisation |
|---|---|
| feat/ | Nouvelle fonctionnalité |
| fix/ | Correction d'un bug |
| docs/ | Documentation |
| chore/ | Maintenance et configuration |
| test/ | Ajout ou modification de tests |

Exemples :

- `feat/collecte-rss`
- `feat/airflow`
- `fix/parser-date`
- `docs/architecture`
- `test/ci-failure`

## Workflow de développement

1. Récupérer la dernière version de main.
2. Créer une branche dédiée.
3. Développer la fonctionnalité.
4. Exécuter les tests et le lint.
5. Créer un commit.
6. Pousser la branche sur GitHub.
7. Ouvrir une Pull Request vers main.
8. Demander une revue à un autre membre de l'équipe.
9. Fusionner après validation des contrôles et approbation.

Exemple :

```bash
git switch main
git pull --ff-only origin main
git switch -c feat/ma-fonctionnalite
```

## Conventions des commits

Les messages de commit suivent le format :

```text
type: description courte
```

Exemples :

```text
feat: add RSS parser
fix: correct publication date
docs: update README
test: add parser unit tests
chore: update Docker configuration
ci: update GitHub Actions workflow
```

## Contrôles avant un push

```bash
./bin/test
```

Les contrôles Ruff et Pytest doivent réussir.

Les nouvelles fonctionnalités doivent être accompagnées de tests adaptés.

## Règles de fusion

- Une Pull Request est obligatoire.
- Une approbation par un autre membre de l'équipe est obligatoire.
- Les contrôles CI doivent réussir avant la fusion.
- Un membre disposant des droits nécessaires peut fusionner après validation.
- Aucun force push sur main.

## Gestion des fichiers sensibles

Ne jamais versionner :

- Les fichiers `.env`.
- Les mots de passe et les tokens.
- Les environnements virtuels Python.
- Les caches Python.
- Les données générées par la collecte.
- Les paramètres personnels de l'éditeur.

Les exemples de configuration sont documentés dans `.env.example`.

## Infrastructure

Toute modification de l'environnement doit être décrite dans le dépôt afin de garantir sa reproductibilité.

Docker Compose constitue la référence de l'environnement de développement.

## Respect des sources de presse

Les conditions d'utilisation des éditeurs doivent être respectées.

Seules les métadonnées et les extraits autorisés sont conservés. Le texte intégral des articles n'est pas collecté.