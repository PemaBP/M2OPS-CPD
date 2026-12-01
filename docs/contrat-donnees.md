
# Contrat de données — Gazette M2OPS-CPD

## 1. Objectif

Ce document définit les engagements de qualité,
de fraîcheur, de traçabilité, de conservation
et d'utilisation des données du projet Gazette.

Il constitue le contrat de données entre les
composants de collecte, de nettoyage et les
futurs composants de production des éditions.

## 2. Périmètre

Les données proviennent de flux RSS et Atom
de la presse quotidienne nationale et régionale.

Les sources sont référencées dans sources.csv
et enregistrées dans la table PostgreSQL sources.

Le périmètre actuel comprend :

- 25 sources référencées ;
- 9 sources actives disposant d'un flux validé ;
- 16 sources inactives en attente de validation.

Les sources inactives ne sont pas collectées.

## 3. Organisation des données

### 3.1. Données brutes

Les articles collectés sont enregistrés sous
forme de fichiers JSON dans articles_bruts/.

Chaque article possède un identifiant déterministe
calculé à partir de sa source et de son lien.

Les champs sont décrits dans docs/donnees.md.

La collecte répétée d'un même article ne doit
pas entraîner la création de plusieurs fichiers.

### 3.2. Données propres

Les articles normalisés et validés sont enregistrés
dans la table PostgreSQL articles_propres.

Les champs obligatoires comprennent notamment :

- id ;
- source ;
- lien ;
- titre ;
- titre_normalise ;
- publie_le ;
- recupere_le ;
- nettoye_le.

Le résumé peut être vide.

Les dates sont normalisées en UTC.

Le résumé normalisé est limité à 500 caractères.
Cette limite technique ne constitue pas une
autorisation juridique de reproduction.

### 3.3. Données rejetées

Les articles exclus sont référencés dans
la table PostgreSQL rejets.

Chaque rejet conserve :

- l'identifiant de l'article brut ;
- la source ;
- le lien ;
- le titre ;
- l'identifiant de la règle appliquée ;
- le motif du rejet ;
- la date du rejet ;
- l'article de référence en cas de doublon.

Cette organisation garantit la traçabilité
des décisions de nettoyage.

## 4. Engagements de fraîcheur

La collecte est planifiée toutes les 30 minutes
par Apache Airflow.

Expression CRON :

    */30 * * * *

Le nettoyage et les contrôles de qualité sont
exécutés après chaque collecte réussie.

La fréquence cible est donc de 48 passages
par période de 24 heures.

L'objectif de fraîcheur est de rendre disponibles
les nouveaux articles dans un délai maximal cible
de 60 minutes après leur disponibilité dans
un flux RSS ou Atom accessible.

Ce délai constitue un objectif de service,
et non une garantie absolue.

Il dépend notamment :

- de la disponibilité des flux ;
- des délais de publication des éditeurs ;
- de la disponibilité du réseau ;
- du fonctionnement de Docker et d'Airflow ;
- des éventuelles erreurs de collecte.

La future édition quotidienne est prévue
à 7 heures, heure de Paris.

Elle utilisera une fenêtre éditoriale de
24 heures.

La génération des éditions n'est pas encore
implémentée au stade du TD4.

## 5. Engagements de qualité

Les règles de normalisation et d'exclusion
sont documentées dans docs/qualite.md.

Le nettoyage comprend :

- suppression des balises HTML ;
- décodage des entités HTML ;
- correction des espaces ;
- correction de certains encodages défectueux ;
- normalisation des dates en UTC ;
- limitation de la longueur des résumés ;
- exclusion des contenus non éditoriaux ;
- détection des doublons exacts ;
- détection des doublons approximatifs.

Le dédoublonnage approximatif utilise
la similarité de Jaccard avec un seuil de 0,85.

Aucun modèle d'intelligence artificielle
n'est utilisé pour le filtrage au stade du TD4.

## 6. Contrôles opérationnels

Les contrôles suivants sont exécutés après
chaque passage du pipeline.

| Identifiant | Indicateur | Seuil |
|---|---|---|
| Q01_dates_futures | Articles propres datés dans le futur | 0 |
| Q02_titres_vides | Articles propres sans titre | 0 |
| Q03_taux_rejet | Taux de rejet par source et par passage | Maximum 80 % |

Le taux de rejet est calculé ainsi :

    taux = articles rejetés / articles entrants × 100

Une source sans nouvel article n'est pas
évaluée pour son taux de rejet.

Un taux exactement égal à 80 % est accepté.

En cas de violation :

1. Le contrôle retourne un statut ECHEC.
2. Une notification est envoyée sur Discord.
3. La tâche Airflow est déclarée en échec.
4. L'équipe analyse la cause de l'anomalie.

Les contrôles sont réalisés sur les données
réelles de PostgreSQL et les statistiques
du passage de nettoyage.

## 7. Rapports et observabilité

Chaque passage de nettoyage produit :

- un rapport Markdown ;
- un rapport JSON ;
- une mise à jour du rapport quotidien.

Les rapports sont enregistrés dans rapports/.

Ils contiennent :

- le nombre d'articles entrants ;
- le nombre d'articles conservés ;
- le nombre d'articles rejetés ;
- le nombre d'articles déjà traités ;
- le taux global de rejet ;
- les statistiques par source ;
- les statistiques par règle ;
- les cinq principaux motifs de rejet ;
- jusqu'à cinq exemples d'articles rejetés.

Les exemples correspondent aux premiers
rejets du passage, et non à un classement
par gravité.

Les métriques des contrôles opérationnels
sont également disponibles dans les logs Airflow.

Les notifications sont envoyées dans le salon
Discord privé #alertes-qualite du serveur M2OPS-CPD.

Le webhook est configuré dans une variable
d'environnement et ne doit jamais être
versionné dans Git.

## 8. Politique de conservation

La politique de conservation cible est la suivante :

| Données | Conservation cible |
|---|---|
| Articles bruts | 90 jours |
| Articles propres | 90 jours |
| Rejets et métadonnées de traçabilité | 90 jours |
| Rapports de qualité | 90 jours |
| Futures éditions quotidiennes | 30 jours en stockage actif, puis archivage à froid |

La suppression des données devra préserver
la cohérence des références entre les articles
propres, les articles bruts et les rejets.

La politique de conservation est définie
mais sa mise en oeuvre automatique n'est
pas encore réalisée au stade du TD4.

## 9. Conditions d'utilisation et confidentialité

Le projet privilégie les métadonnées
éditoriales accessibles dans les flux autorisés :

- titres ;
- liens ;
- dates de publication ;
- sources ;
- rubriques ;
- extraits autorisés.

Le projet ne prévoit pas :

- la récupération intégrale des articles ;
- le contournement des abonnements payants ;
- la collecte de profils utilisateurs ;
- la collecte de commentaires ;
- la constitution de fichiers de données
  personnelles à partir des lecteurs.

Les titres et extraits peuvent néanmoins
contenir des informations relatives à des
personnes mentionnées dans l'actualité.

Les conditions de réutilisation doivent
être vérifiées individuellement pour
chaque source.

La disponibilité publique d'un flux RSS
ne constitue pas une autorisation générale
de reproduction ou de redistribution.

Les conditions juridiques des sources
restent à valider dans sources.csv.

## 10. Gestion des incidents

Les incidents de collecte sont enregistrés
dans les logs structurés.

Une source est désactivée après trois
échecs consécutifs de collecte.

Les erreurs de qualité sont signalées
dans Airflow et sur Discord.

L'équipe doit examiner les rapports,
identifier les anomalies et documenter
les modifications apportées aux règles.

Toute modification d'une règle doit
être accompagnée de tests unitaires.

Les données brutes sont conservées afin
de permettre une analyse des rejets.

## 11. Validation et évolution du contrat

Le contrat est versionné dans Git.

Toute modification significative des champs,
des seuils, des règles ou de la politique
de conservation doit être documentée.

Les tests automatisés sont exécutés dans
la CI GitHub Actions.

Les contrôles opérationnels sont exécutés
dans Airflow sur les données réelles.

Le contrat sera enrichi lors des prochains
travaux dirigés, notamment pour la production
des éditions et leur exploitation.

## 12. Limites actuelles

- Seules 9 sources sont actuellement actives.
- Les conditions juridiques restent à vérifier.
- Le fonctionnement continu dépend du poste
  local hébergeant Docker.
- La fraîcheur cible n'est pas encore mesurée
  par un indicateur opérationnel dédié.
- La purge automatique n'est pas implémentée.
- Le dédoublonnage peut produire des faux positifs.
- Une erreur d'écriture du rapport après
  validation en base peut entraîner une perte
  des statistiques du passage concerné.
- Les notifications Discord ne disposent
  pas encore de mécanisme de nouvelle tentative.

  Depuis le 1er décembre 2026, le dédoublonnage
approximatif vérifie également la compatibilité
des nombres et des marqueurs de négation présents
dans les titres.

Cette protection vise à limiter les faux positifs
sans modifier le seuil de similarité.
