# Stratégie CI/CD — M2OPS-CPD

## Compétences C7.2 et C8.2

1. Le code source est versionné dans un dépôt GitHub partagé.
2. La branche `main` représente la version stable du projet.
3. Chaque fonctionnalité est développée sur une branche dédiée.
4. Toute fusion dans `main` nécessite une Pull Request et une approbation.
5. GitHub Actions automatise les contrôles lors des push sur les branches configurées et des Pull Requests vers `main`.
6. Ruff vérifie la qualité du code Python.
7. Pytest exécute les tests unitaires du parseur RSS.
8. L'image Docker est construite après la réussite des contrôles.
9. Après un push sur `main`, l'image est publiée dans GHCR avec un tag au format `YYYYMMDDHHMMSS-sha`.
10. Docker Compose décrit l'environnement de développement. Aucun déploiement automatique n'est réalisé au TD 2.