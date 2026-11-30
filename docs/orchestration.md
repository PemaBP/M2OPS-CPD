# Orchestration de la collecte — M2OPS-CPD

## 1. Choix de l'orchestrateur

L'équipe utilise Apache Airflow 2.11.0 avec LocalExecutor.

Airflow a été retenu pour les raisons suivantes :

- Planification automatique des traitements.
- Visualisation des exécutions et de leur état.
- Centralisation des journaux.
- Gestion des relances en cas d'échec.
- Définition des workflows sous forme de code Python.
- Possibilité d'ajouter progressivement les traitements de qualité, de regroupement thématique et de publication.

Une solution cron aurait été plus légère, mais Airflow offre une meilleure traçabilité et facilite l'évolution du pipeline.

## 2. Infrastructure

L'infrastructure locale repose sur Docker Compose.

Les services utilisés sont :

- PostgreSQL 16 : stockage des sources et des métadonnées Airflow.
- Airflow Webserver : interface de supervision.
- Airflow Scheduler : planification des traitements.
- Airflow Init : initialisation de la base de métadonnées.
- App : exécution indépendante du collecteur Python.

Les bases `gazette` et `airflow` sont séparées.

Les données brutes sont conservées dans le dossier `articles_bruts/`, partagé avec les conteneurs.

## 3. DAG de collecte

Le DAG est défini dans `dags/collecte_presse.py`.

| Paramètre | Valeur |
|---|---|
| Identifiant | collecte_presse |
| Planification | */30 * * * * |
| Fréquence | 30 minutes |
| Fuseau horaire | Europe/Paris |
| Executor | LocalExecutor |
| Catchup | False |
| Exécutions simultanées | 1 |
| Relances Airflow | 1 |
| Délai de relance | 5 minutes |

## 4. Fiabilité

Le collecteur parcourt les sources actives de PostgreSQL.

Les requêtes HTTP utilisent des timeouts, des en-têtes conditionnels ETag et Last-Modified, ainsi qu'un User-Agent identifiable.

Les erreurs transitoires entraînent de nouvelles tentatives avec un backoff exponentiel.

Une source est mise en sommeil après trois collectes consécutives en échec.

Les articles sont enregistrés avec un identifiant déterministe fondé sur le couple source et lien afin d'éviter les doublons.

## 5. Démarrage

Après initialisation des bases, application de la migration et création du compte administrateur :

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.airflow.yml \
  up -d airflow-webserver airflow-scheduler
```

L'interface est accessible à l'adresse :

http://localhost:8080

Le DAG collecte_presse doit être activé depuis l'interface.

## 6. Supervision

Les exécutions sont consultables depuis l'interface Airflow.

Les journaux structurés indiquent pour chaque source :

- Le statut de la collecte.
- Le nombre d'articles reçus.
- Le nombre d'articles écrits.
- Le nombre d'articles ignorés.
- La durée de collecte.
- Le nombre d'échecs consécutifs.
- L'état actif ou en sommeil.

## 7. Résultats de validation

Validation réalisée le 30 novembre 2026 :

- 7 tests automatisés réussis.
- 9 sources opérationnelles lors de la validation initiale.
- 3 exécutions Airflow réussies.
- 2 exécutions automatiques.
- 1 exécution manuelle.
- 324 articles bruts collectés.

| Source | Articles |
|---|---:|
| La Dépêche du Midi | 106 |
| Libération | 53 |
| Franceinfo | 34 |
| Le Figaro | 27 |
| Le Dauphiné libéré | 25 |
| Le Bien Public | 24 |
| DNA | 22 |
| Le Monde | 22 |
| Médiapart | 11 |
| Total | 324 |

## 8. Limites actuelles

L'infrastructure fonctionne sur la machine locale d'un membre de l'équipe.

La collecte dépend de la disponibilité de cette machine, de Docker Desktop et de la connexion Internet.

Seize sources restent à compléter dans le catalogue.

Les conditions d'utilisation des éditeurs doivent être vérifiées avant republication.

L'infrastructure de production et la supervision avancée seront mises en place lors des prochains TD.