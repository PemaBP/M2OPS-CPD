# Qualité des données — M2OPS-CPD

## 1. Objectif

Garantir la qualité, la fraîcheur, la pertinence et la cohérence des articles destinés à la gazette quotidienne.

Le pipeline doit identifier les contenus indésirables, normaliser les données et limiter les répétitions entre les différentes sources de presse.

## 2. Observation des données brutes

Analyse réalisée le 30 novembre 2026 à partir des données collectées automatiquement par Apache Airflow.

### Bilan initial

- 25 sources référencées.
- 9 sources opérationnelles lors de la validation initiale.
- 324 articles lors du premier bilan Airflow.
- 4 anomalies individuelles détectées lors de l'analyse.
- 14 groupes de titres identiques après normalisation.
- 32 articles appartenant à ces groupes.
- 18 occurrences redondantes potentielles.

### Dix exemples réels de contenus à écarter ou à contrôler

| N° | Source | Titre ou sujet observé | Motif | Traitement envisagé |
|---|---|---|---|---|
| 1 | La Dépêche du Midi | La Dépêche du Midi lance son espace jeux : à vos neurones, prêts, jouez ! | Promotion de jeux et article ancien | R04_jeux |
| 2 | Le Figaro | Approuvez-vous le projet d'alliance des droites en Espagne ? | Sondage et résumé vide | R11_sondage |
| 3 | Le Figaro | Rima Hassan, l'« influenceuse » qui accélère la « hooliganisation » de la politique | Publication du 19/08/2026 | Filtre de fraîcheur |
| 4 | La Dépêche du Midi | CARTE. Prix des carburants : tarifs, stations et bornes de recharge électrique les moins chères… | Publication du 17/09/2026 | Filtre de fraîcheur |
| 5 | Le Dauphiné libéré | Disparition de Marion Wagon : 30 ans après, une perquisition et des fouilles en cours chez un suspect | Titre également présent dans DNA | R08_doublon_exact |
| 6 | DNA | Fruits et légumes, viande… voici les prix qui augmenteront le plus en 2027, et pourquoi | Titre équivalent dans deux autres médias | R08_doublon_exact |
| 7 | Le Dauphiné libéré | Présidentielle 2027 : qu'est-ce que changerait le droit de vote à 16 ans ? | Titre également présent dans Le Bien Public | R08_doublon_exact |
| 8 | Le Dauphiné libéré | Rénovation : les 5 signaux d'alerte que les propriétaires ne doivent pas ignorer | Titre également présent dans Le Bien Public | R08_doublon_exact |
| 9 | DNA | Disparition du frère aîné de Brigitte Macron | Titre identique dans deux autres médias | R08_doublon_exact |
| 10 | La Dépêche du Midi | Rima Hassan condamnée à six mois de prison avec sursis pour apologie du terrorisme | Titre également présent dans Le Figaro | R08_doublon_exact |

Les exemples proviennent des flux réellement collectés. Certains titres sont abrégés pour faciliter la lecture.

Les articles anciens ne sont pas nécessairement de mauvaise qualité : ils sont simplement inadaptés à une édition quotidienne récente.

Les titres identiques constituent des candidats au dédoublonnage. Leur contenu et leur contexte doivent être pris en compte avant de confirmer leur exclusion.

## 3. Règles d'exclusion envisagées

| Identifiant | Catégorie | Justification | Exemple |
|---|---|---|---|
| R01_publi | Publicité | Écarter les contenus promotionnels | Contenu partenaire |
| R02_horoscope | Horoscope | Écarter les contenus astrologiques | Horoscope du jour |
| R03_tv | Programme TV | Écarter les grilles de programmes | Programme TV de ce soir |
| R04_jeux | Jeux et concours | Écarter les contenus ludiques non informatifs | Lancement d'un espace jeux |
| R05_titre_vide | Titre vide | Garantir un titre exploitable | Chaîne vide |
| R06_date_future | Date future | Garantir la cohérence temporelle | Publication postérieure à la collecte |
| R07_date_invalide | Date invalide ou absente | Garantir une date exploitable | Date non interprétable |
| R08_doublon_exact | Titre normalisé identique | Éviter les répétitions entre médias | Même titre dans DNA et Le Dauphiné libéré |
| R09_doublon_proche | Titres similaires | Limiter les contenus redondants | Similarité de Jaccard élevée |
| R10_commerce | Promotion commerciale | Écarter les offres commerciales | Code promotionnel |
| R11_sondage | Sondage participatif | Écarter les consultations non informatives | Question invitant le lecteur à voter |

Les exemples génériques de cette section illustrent les règles envisagées et ne constituent pas tous des observations réelles.

## 4. Normalisation prévue

- Suppression des balises HTML.
- Décodage des entités HTML.
- Correction des problèmes d'encodage identifiables.
- Normalisation des espaces.
- Conversion des dates en UTC.
- Limitation de la longueur des extraits.
- Normalisation des titres pour le dédoublonnage.

## 5. Contrôles de qualité prévus

Après chaque passage du pipeline :

- Aucun titre vide dans les articles propres.
- Aucune date future.
- Aucune date invalide.
- Aucun doublon exact selon la clé retenue.
- Taux de rejet inférieur ou égal à 80 % pour chaque source ayant fourni des articles.
- Traçabilité entre les articles propres, les rejets et les articles bruts.

Une alerte sera déclenchée lorsqu'un contrôle échoue.

## 6. Rapport de qualité

Chaque passage devra produire un rapport contenant :

- Le nombre d'articles entrants.
- Le nombre d'articles conservés.
- Le nombre d'articles rejetés.
- Les rejets par règle.
- Les rejets par source.
- Les cinq motifs de rejet les plus fréquents.
- Les résultats des contrôles de qualité.

Les rapports seront archivés dans le dossier `rapports/`.

## 7. Historique des ajustements

| Date | Modification | Justification |
|---|---|---|
| 30/11/2026 | Première exploration des données | Identification d'un contenu de jeux |
| 30/11/2026 | Analyse des anomalies temporelles | Identification de trois publications anciennes |
| 30/11/2026 | Analyse des titres normalisés | Identification de 14 groupes de titres identiques |
| 30/11/2026 | Proposition de la règle R11_sondage | Identification d'un sondage dans Le Figaro |

Les règles seront implémentées et testées au TD4. Leurs seuils seront ajustés à partir des rapports de qualité observés pendant trois matins consécutifs.

## 8. Paramètres du dédoublonnage

Le dédoublonnage repose sur deux règles déterministes :

- R08_doublon_exact : égalité des titres après normalisation des caractères, de la casse, de la ponctuation et des espaces.
- R09_doublon_proche : coefficient de Jaccard supérieur ou égal à 0,85.

Le dédoublonnage approximatif nécessite au moins cinq mots distincts dans chaque titre.

La règle de dédoublonnage exact est prioritaire sur la règle approximative.

L'identifiant de l'article de référence et le score de similarité permettent de justifier la décision de rejet.

Les paramètres initiaux sont provisoires et seront évalués à partir des rapports de qualité réels.

La méthode ne repose sur aucun modèle d'intelligence artificielle. Elle présente toutefois des limites : deux titres similaires peuvent correspondre à des informations différentes, et deux titres différents peuvent traiter du même événement.