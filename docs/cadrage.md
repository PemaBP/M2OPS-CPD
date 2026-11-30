# Note de cadrage — M2OPS-CPD

**Projet :** Plateforme de veille de la presse nationale et régionale  
**Formation :** Master 2 — M2OPS  
**Compétence visée :** C7.1 — Veille technologique et choix argumentés des solutions techniques.

## 1. Contexte et besoin

Le projet M2OPS-CPD vise à automatiser la collecte et l'analyse de la presse française afin de produire chaque matin, à 7 h, une édition présentant les principaux thèmes abordés par les médias nationaux et régionaux.

L'objectif est de faciliter l'accès à l'information en regroupant les sujets similaires et en permettant aux lecteurs de consulter les publications originales.

À terme, la plateforme couvrira les 18 régions françaises ainsi que six médias nationaux.

## 2. Périmètre fonctionnel

Le projet comprend la collecte des flux RSS et Atom, le stockage des métadonnées autorisées, le nettoyage des données, la déduplication, le regroupement thématique, la publication quotidienne et la supervision du pipeline.

Les éditions pourront être filtrées par région, sans nécessiter la collecte de données personnelles.

Sont exclus du périmètre : le scraping des articles intégraux, le contournement des abonnements, la génération de résumés par LLM, les commentaires, les profils utilisateurs et le développement d'une interface graphique complexe.

## 3. Contraintes

- Publication quotidienne à 7 h, heure de Paris.
- Articles publiés dans les 24 heures précédant l'édition.
- Conservation limitée aux titres, extraits autorisés, liens et dates, associés à leur source.
- Respect des conditions d'utilisation des éditeurs.
- Absence de collecte de données personnelles.
- Budget initial nul et environnement reproductible.
- Gestion des erreurs, traçabilité et supervision des traitements.

## 4. Choix technologiques et alternatives

| Domaine | Solution retenue | Alternative et justification |
|---|---|---|
| Collecte | RSS/Atom, Python, Feedparser | Scraping HTML écarté : fragile et juridiquement plus risqué. |
| Ordonnancement | Apache Airflow | Cron écarté : suivi des tâches, dépendances et relances moins intégrés. |
| Stockage brut | Apache Parquet | JSON conservé pour le prototype ; Parquet facilite les traitements analytiques. |
| Stockage nettoyé | PostgreSQL | SQLite écarté pour la cible collaborative et les accès concurrents. |
| Regroupement | TF-IDF, puis expérimentation BERTopic | TF-IDF constitue une référence légère ; BERTopic sera évalué pour sa pertinence sémantique et son coût. |
| Supervision | Logs structurés, Prometheus et Grafana | Logs seuls insuffisants pour suivre les indicateurs et déclencher des alertes. |
| Infrastructure | Docker et Docker Compose | Installations manuelles écartées ; OpenTofu ou Terraform seront évalués selon l'hébergement fourni. |
| CI/CD | GitHub Actions et GHCR | GitLab CI non retenu, car le dépôt de l'équipe est hébergé sur GitHub. |

## 5. Architecture cible

Le pipeline est organisé en six étapes : collecte des flux, stockage brut, nettoyage et contrôle qualité, regroupement thématique, livraison de l'édition et supervision.

Airflow assurera l'ordonnancement des traitements. Docker Compose décrira l'environnement de développement et GitHub Actions automatisera les contrôles, les tests et la publication des images Docker.

## 6. Risques et mesures de maîtrise

Les principaux risques sont l'indisponibilité des flux, les changements de format, les restrictions juridiques, les doublons, les dates invalides et les retards de publication.

Ils seront maîtrisés par la validation des sources, les délais d'attente HTTP, les tentatives de relance, les contrôles qualité, les tests automatisés, les journaux structurés et les alertes.

## 7. Organisation de l'équipe

L'équipe est composée de trois membres. La répartition proposée couvre trois responsabilités complémentaires : collecte et qualité des données ; infrastructure, CI/CD et orchestration ; analyse thématique, publication et supervision.

Les contributions sont réalisées sur des branches dédiées, avec revue obligatoire avant fusion dans main.

## 8. Critères de réussite

Le projet sera considéré comme opérationnel lorsque l'édition quotidienne sera produite automatiquement, dans les délais, à partir de sources autorisées, avec des traitements reproductibles, testés et supervisés.