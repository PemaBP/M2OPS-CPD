# MLOps — Regroupement thématique des articles de presse

## 1. Objectif

Le pipeline MLOps transforme les articles collectés et nettoyés en groupes thématiques destinés à la production quotidienne d'une revue de presse.

Il doit permettre de rapprocher les articles traitant d'un même événement, y compris lorsqu'ils proviennent de médias différents ou utilisent des formulations différentes.

L'approche retenue repose sur des modèles préentraînés, sans entraînement supplémentaire, sans API payante et avec une exécution sur CPU.

## 2. Architecture du pipeline

Le traitement suit les étapes suivantes :

1. Sélection des articles propres publiés au cours des dernières 24 heures.
2. Construction du texte à partir du titre et du résumé.
3. Calcul ou récupération des embeddings.
4. Regroupement thématique.
5. Calcul des métriques de clustering.
6. Extraction des mots-clés.
7. Sélection des articles représentatifs.
8. Génération des intitulés éditoriaux.
9. Enregistrement des résultats et des artefacts.

La configuration est centralisée dans `config/clustering.yaml`.

## 3. Vectorisation des articles

### Modèle retenu

| Paramètre | Valeur |
|---|---|
| Modèle | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 |
| Révision | e8f8c211226b894fcb81acc59f3b34ba3efd5f42 |
| Dimension | 384 |
| Taille des lots | 32 |
| Périphérique | CPU |
| Normalisation | Activée |
| Fenêtre temporelle | 24 heures |

Ce modèle a été retenu pour sa capacité à représenter des textes multilingues, sa taille relativement limitée et sa compatibilité avec une infrastructure CPU.

Les textes vectorisés sont constitués uniquement des titres et des résumés disponibles dans les articles propres.

### Cache des embeddings

Les vecteurs sont conservés dans la table PostgreSQL `embeddings`.

Le cache repose sur :

- l'identifiant de l'article ;
- le nom du modèle ;
- la révision du modèle ;
- l'empreinte SHA-256 du texte d'entrée et de la configuration de normalisation.

Un vecteur existant est réutilisé lorsque ces informations correspondent. Une modification du texte ou du modèle entraîne un nouveau calcul.

Cette approche réduit le temps de traitement et évite de recalculer les embeddings à chaque exécution quotidienne.

### Validation sur dix articles réels

Une première expérimentation a été réalisée sur dix articles.

| Indicateur | Premier passage | Deuxième passage |
|---|---:|---:|
| Articles | 10 | 10 |
| Vecteurs calculés | 10 | 0 |
| Vecteurs réutilisés | 0 | 10 |
| Durée | 6,021 s | 0,011 s |

Les vecteurs obtenus présentent une dimension de 384. Leur forme, leur normalisation et la validité numérique de leurs valeurs sont contrôlées.

## 4. Comparaison des algorithmes de clustering

Trois approches ont été comparées sur un même corpus de 645 articles réels.

### K-Means

K-Means répartit les articles dans un nombre prédéfini de groupes.

Avantages :

- simplicité ;
- rapidité ;
- comportement reproductible avec une graine fixée.

Limites :

- nombre de groupes à définir à l'avance ;
- affectation obligatoire de tous les articles ;
- risque de rapprochements artificiels entre sujets différents.

### HDBSCAN

HDBSCAN identifie des groupes à partir de la densité des représentations vectorielles.

Avantages :

- nombre de thèmes déterminé automatiquement ;
- possibilité de laisser des articles non classés ;
- adaptation à des groupes de tailles différentes.

Limites :

- sensibilité aux paramètres de densité ;
- proportion potentiellement importante d'articles non classés.

### Clustering hiérarchique agglomératif

Cette approche construit progressivement des groupes en rapprochant les articles selon leur similarité.

Avantages :

- représentation hiérarchique des rapprochements ;
- possibilité d'utiliser une distance cosinus.

Limites :

- coût de calcul croissant avec le volume ;
- risque de formation de groupes trop importants ;
- nombre de groupes fixé dans notre expérimentation.

### Résultats comparatifs

| Métrique | K-Means | HDBSCAN | Agglomératif |
|---|---:|---:|---:|
| Articles | 645 | 645 | 645 |
| Nombre de thèmes | 15 | 24 | 15 |
| Articles classés | 645 | 278 | 645 |
| Articles non classés | 0 | 367 | 0 |
| Taux de bruit | 0 % | 56,90 % | 0 % |
| Taille médiane | 42 | 6 | 10 |
| Taille maximale | 72 | 44 | 466 |
| Part du plus grand thème | 11,16 % | 6,82 % | 72,25 % |
| Silhouette | 0,1315 | 0,3668 | 0,0177 |

La silhouette de HDBSCAN est calculée sur les articles classés, hors bruit. Sa comparaison avec les autres algorithmes doit donc être interprétée avec prudence.

HDBSCAN a été retenu pour sa capacité à produire des groupes plus fins sans imposer une affectation artificielle à tous les articles.

## 5. Sélection des paramètres HDBSCAN

Quatre configurations ont été comparées sur le même corpus de 645 articles.

| Configuration | min_cluster_size | min_samples | Thèmes | Bruit | Silhouette |
|---|---:|---:|---:|---:|---:|
| A | 5 | 3 | 24 | 56,90 % | 0,3668 |
| B | 3 | 2 | 61 | 41,40 % | 0,3749 |
| C | 4 | 2 | 39 | 46,20 % | 0,3371 |
| D | 5 | 2 | 29 | 51,01 % | 0,3255 |

La configuration B a été retenue comme configuration initiale.

Paramètres :

- algorithme : HDBSCAN ;
- min_cluster_size : 3 ;
- min_samples : 2 ;
- métrique : euclidienne.

Cette configuration constitue un compromis entre couverture du corpus, finesse des thèmes et cohérence interne.

Elle reste provisoire jusqu'à la mise en place du processus d'évaluation du TD6.

## 6. Nommage initial par TF-IDF

Le nommage initial repose sur l'extraction de mots-clés TF-IDF à partir des titres des articles appartenant à chaque groupe.

Le traitement utilise :

- des mots et expressions de deux mots ;
- une liste de mots vides français ;
- un maximum de cinq mots-clés par thème ;
- une réduction des répétitions entre mots-clés.

Cette méthode constitue une solution légère, déterministe et indépendante d'un modèle génératif.

Les premières observations ont néanmoins montré que les intitulés obtenus étaient parfois trop courts ou insuffisamment explicites pour une revue de presse.

## 7. Sélection des articles représentatifs

Pour chaque groupe, un centroïde est calculé à partir des embeddings normalisés.

Les articles sont ensuite classés selon leur similarité cosinus avec ce centroïde.

L'article le plus proche est considéré comme l'article central du groupe.

Cette sélection permet de fournir au mécanisme de nommage des exemples représentatifs du sujet plutôt que des articles choisis arbitrairement.

La similarité cosinus constitue un indicateur de proximité sémantique et non une probabilité de pertinence.

## 8. Stockage et traçabilité

La migration `infra/migrations/003_create_mlops_tables.sql` introduit les tables suivantes :

| Table | Fonction |
|---|---|
| embeddings | Cache des représentations vectorielles |
| runs | Historique des exécutions MLOps |
| themes | Thèmes produits pour chaque exécution |
| articles_themes | Affectation des articles aux thèmes |

Chaque exécution possède un identifiant UUID unique.

Les informations suivantes sont enregistrées :

- dates de début et de fin ;
- fenêtre temporelle du corpus ;
- nombre d'articles ;
- empreinte du corpus ;
- modèle d'embedding et révision ;
- versions des bibliothèques ;
- algorithme et paramètres ;
- métriques de clustering ;
- statut de l'exécution ;
- verdict d'évaluation ;
- chemins des artefacts.

Les articles non classés sont identifiés par le label -1.

À ce stade, le verdict est initialisé à `non_evalue`. La séparation entre résultats candidats et résultats validés sera mise en place au TD6.

## 9. Consultation des résultats

Les résultats peuvent être consultés depuis PostgreSQL, les artefacts JSON et les journaux Airflow.

### Dernières exécutions

```sql
SELECT
    id,
    debut_le,
    nombre_articles,
    algorithme,
    statut,
    verdict,
    metriques
FROM runs
ORDER BY debut_le DESC
LIMIT 5;
```

### Thèmes de la dernière exécution réussie

```sql
SELECT
    nom,
    taille,
    mots_cles
FROM themes
WHERE run_id = (
    SELECT id
    FROM runs
    WHERE statut = 'succes'
    ORDER BY debut_le DESC
    LIMIT 1
)
ORDER BY taille DESC;
```

### Artefacts

Chaque exécution produit un répertoire identifié par son UUID contenant :

- `metadata.json` : métadonnées et métriques ;
- `themes.json` : thèmes et informations de nommage ;
- `assignments.json` : affectations des articles.

Les artefacts et les modèles téléchargés ne sont pas versionnés dans Git.

### Tests automatisés

Au 1er décembre 2026, la suite complète du projet comporte 153 tests réussis.

Les tests couvrent notamment les embeddings, le clustering, les métriques, le nommage TF-IDF, la sélection des articles représentatifs, les mécanismes de repli et la production des artefacts.

Les tests automatisés du nommage ne constituent pas une validation de la véracité des intitulés générés.


## Nommage éditorial des thèmes

Le nommage initial par TF-IDF a été enrichi par un mécanisme de génération locale afin de produire des intitulés plus explicites et adaptés à une revue de presse.

### Architecture retenue

- Modèle : Qwen2.5 3B.
- Exécution locale : Ollama, sans API payante.
- Quantification : Q4_K_M.
- Version du prompt : 2.0.
- Digest du modèle : `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.

Pour chaque thème, le pipeline sélectionne jusqu'à dix articles représentatifs selon leur similarité cosinus avec le centroïde du groupe. Les titres, les extraits et les mots-clés TF-IDF sont transmis au modèle pour générer un intitulé éditorial en français.

En cas d'indisponibilité du modèle ou de réponse invalide, un mécanisme de repli permet de conserver un intitulé non génératif.

### Intégration technique

- `src/gazette/representatives.py` : sélection des articles représentatifs.
- `src/gazette/editorial_naming.py` : nommage extractif.
- `src/gazette/generative_naming.py` : génération des intitulés avec Ollama.
- `src/gazette/naming_pipeline.py` : orchestration du nommage.
- `config/clustering.yaml` : configuration du clustering et du nommage.
- `dags/regroupement_presse.py` : orchestration quotidienne avec Airflow.

Depuis les conteneurs Docker, Ollama est accessible via `http://host.docker.internal:11434` dans l'environnement de développement macOS.

## Validation expérimentale du 1er décembre 2026

Run de référence : `7eea0d72-ac2f-48ce-9bd0-31960f14d8c6`.

| Indicateur | Valeur |
|---|---:|
| Articles analysés | 668 |
| Thèmes générés | 65 |
| Articles affectés | 393 |
| Articles non classés | 275 |
| Taux de bruit | 41,17 % |
| Silhouette | 0,3427 |
| Taille médiane | 4 |
| Taille maximale | 30 |
| Part du plus grand thème | 4,49 % |
| Embeddings réutilisés | 604 |
| Embeddings calculés | 64 |
| Intitulés générés | 65 |
| Fallbacks | 0 |
| Durée du nommage | 199,28 s |
| Durée totale du calcul | 206,17 s |

Les résultats sont enregistrés dans PostgreSQL et dans les artefacts associés au run :

- `artefacts/<run_id>/metadata.json`
- `artefacts/<run_id>/themes.json`
- `artefacts/<run_id>/assignments.json`

## Validation de l'orchestration

Le DAG `regroupement_presse` est programmé quotidiennement à 06 h, heure de Paris.

Il comporte deux tâches :

1. `attendre_collecte` : attendre la réussite du contrôle qualité de la collecte.
2. `executer_mlops` : calculer les embeddings, regrouper les articles, nommer les thèmes et enregistrer les résultats.

Une exécution manuelle complète du 1er décembre 2026 à 15:07:56 UTC a confirmé la réussite des deux tâches.

## Limites identifiées

La réussite technique du nommage ne garantit pas la pertinence éditoriale des intitulés.

Plusieurs anomalies ont été observées :

- formulations répétitives ;
- intitulés trop subjectifs ;
- intitulés hors sujet ;
- affirmations nécessitant une vérification par rapport aux articles sources ;
- regroupements occasionnellement hétérogènes.

Le modèle est conservé sans entraînement supplémentaire. L'évaluation, les seuils d'acceptation et les mécanismes de promotion seront traités dans le TD6.

Le déploiement actuel dépend d'une instance locale d'Ollama. Son intégration à l'infrastructure distante sera étudiée au TD7.

## Suivi quotidien

| Date | Observation | Statut |
|---|---|---|
| 01/12/2026 | Validation technique, 65 thèmes nommés, premières anomalies identifiées | Réalisé |
| 02/12/2026 | Observation du regroupement quotidien et analyse manuelle | À réaliser |
| 03/12/2026 | Deuxième observation quotidienne et comparaison des résultats | À réaliser |

Les observations permettront de documenter les thèmes pertinents, les regroupements incohérents et les hypothèses d'amélioration.