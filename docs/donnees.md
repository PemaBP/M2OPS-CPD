# Dictionnaire de données — M2OPS-CPD

## 1. Objectif

Ce document décrit les données manipulées par le pipeline de collecte de presse nationale et régionale. Il constitue le contrat de données initial du projet.

## 2. Catalogue des sources

Le fichier `sources.csv` constitue le référentiel des médias sélectionnés par l'équipe.

| Champ | Description |
|---|---|
| nom | Nom du média |
| type | Presse nationale (PQN) ou régionale (PQR) |
| region | Région géographique associée |
| acces | URL du flux RSS ou Atom |
| conditions | Conditions d'utilisation du média |
| notes | Informations complémentaires |

## 3. Table PostgreSQL : sources

| Champ | Type | Description |
|---|---|---|
| id | BIGINT | Identifiant unique |
| nom | TEXT | Nom unique du média |
| type | TEXT | PQN ou PQR |
| region | TEXT | Région associée |
| url_flux | TEXT | Adresse du flux |
| actif | BOOLEAN | Autorisation de collecte |
| derniere_reussite | TIMESTAMPTZ | Dernière collecte réussie |
| echecs_consecutifs | INTEGER | Nombre d'échecs successifs |
| etag | TEXT | Identifiant HTTP de version |
| last_modified | TEXT | Dernière modification HTTP |

Une source sans URL est désactivée. Une source opérationnelle est mise en sommeil après trois collectes consécutives en échec.

## 4. Stockage brut

Les articles sont enregistrés au format JSON dans le répertoire `articles_bruts/`, à raison d'un fichier par article.

| Champ | Type | Description |
|---|---|---|
| id | String | Identifiant SHA-256 |
| source | String | Nom du média |
| lien | String | URL de l'article |
| titre | String | Titre issu du flux |
| resume | String | Extrait fourni par le flux |
| publie_le | String ou null | Date de publication originale |
| recupere_le | String | Date de collecte en UTC |
| rubrique | Array | Catégories éditoriales |
| payload | Object | Métadonnées sélectionnées du flux |

## 5. Idempotence

La clé naturelle est le couple `(source, lien)`.

Un identifiant SHA-256 déterministe est calculé à partir de cette clé. Un article déjà enregistré n'est pas réécrit lors d'une nouvelle collecte.

## 6. Fréquence et fraîcheur

- Collecte planifiée toutes les 30 minutes.
- Édition quotidienne prévue à 7 h, heure de Paris.
- Articles de moins de 24 heures pour l'édition quotidienne.
- Dates normalisées en UTC lors du traitement de qualité.

## 7. Conformité et rétention

Le projet ne collecte pas volontairement le texte intégral des articles, les commentaires, les profils utilisateurs ou les images.

Les extraits et métadonnées conservés doivent respecter les conditions d'utilisation des éditeurs.

Politique de rétention proposée :

- Données brutes : 90 jours.
- Éditions quotidiennes : 30 jours en stockage courant.
- Éditions anciennes : archivage en stockage froid.

Cette politique sera implémentée et validée lors des prochaines étapes.

## 8. Traçabilité

Chaque article possède un identifiant déterministe et une source identifiable.

Au TD4, les articles propres et les rejets conserveront une référence vers l'article brut correspondant.

## 9. État initial au 30 novembre 2026

- 25 sources référencées.
- 9 sources disposant d'un flux fonctionnel.
- 16 sources restant à compléter.
- 284 articles bruts collectés lors de la validation initiale.
- Aucun échec consécutif sur les neuf sources opérationnelles.

Les conditions d'utilisation des éditeurs restent à vérifier avant toute republication.