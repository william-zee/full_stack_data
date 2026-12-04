# Réputation des prêteurs et avis après prêt
**Statut : validée**

## 1. Le problème

Six utilisateurs sur dix disent hésiter à emprunter du matériel à une personne qu'ils ne connaissent pas. Les prêteurs, de leur côté, ne disposent pas d'un moyen de construire une réputation à partir de prêts réellement effectués sur GearShare.

Sans retours d'expérience vérifiables, les emprunteurs manquent d'éléments pour se sentir en confiance et les prêteurs réguliers ne peuvent pas valoriser leur fiabilité.

## 2. L'hypothèse et la métrique

Si GearShare permet aux emprunteurs de noter un prêteur après un prêt explicitement clôturé et rend sa réputation visible sur ses annonces, alors les emprunteurs hésiteront moins et réserveront davantage auprès des prêteurs ayant déjà des retours positifs.

- **Métrique principale :** taux de réservation par consultation d'annonce, comparé selon la présence et le niveau des avis du prêteur.
- **Métrique complémentaire :** part des utilisateurs déclarant hésiter à réserver auprès d'un inconnu, mesurée avec la même question d'enquête avant et après le lancement.
- **À établir avant lancement :** valeurs de référence, fenêtre de mesure et objectif de progression; aucun seuil cible n'a été fourni.

## 3. Les utilisateurs concernés

- **Emprunteur :** consulter la réputation du prêteur avant de réserver; après un prêt terminé, partager son expérience par une note et, éventuellement, un commentaire.
- **Prêteur :** clôturer explicitement un prêt actif et construire une réputation à partir des avis laissés par les emprunteurs de ses réservations terminées.
- **Visiteur non connecté :** consulter la note moyenne et le nombre d'avis affichés sur une annonce, sans pouvoir déposer d'avis.
- **GearShare :** afficher une réputation fondée uniquement sur des prêts réellement effectués sur la plateforme.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt

En tant que prêteur, je veux clôturer explicitement un prêt actif afin de confirmer qu'il a réellement eu lieu et de permettre à l'emprunteur de laisser un avis.

- **AC-01.1**
  - **Given** un prêteur authentifié propriétaire du matériel et une réservation active
  - **When** il confirme la clôture du prêt
  - **Then** la réservation est marquée comme terminée et l'emprunteur peut déposer son avis.
- **AC-01.2**
  - **Given** une réservation inexistante, non active ou déjà terminée, ou un utilisateur non connecté, l'emprunteur ou un tiers
  - **When** cette personne tente de clôturer le prêt
  - **Then** la clôture est refusée et la réservation ne change pas d'état.

### US-02 — Déposer un avis après un prêt

En tant qu'emprunteur, je veux noter le prêteur après la clôture de mon prêt afin de partager une expérience utile aux prochains emprunteurs et de contribuer à sa réputation.

- **AC-02.1**
  - **Given** un emprunteur authentifié et une réservation terminée par le prêteur
  - **When** il soumet une note entière de 1 à 5, avec ou sans commentaire
  - **Then** un avis est enregistré pour cette réservation et ne peut plus être modifié ni supprimé par l'utilisateur.
- **AC-02.2**
  - **Given** une réservation inexistante, non terminée, annulée, ou pour laquelle un avis existe déjà
  - **When** un utilisateur tente de déposer un avis
  - **Then** l'avis est refusé.
- **AC-02.3**
  - **Given** un utilisateur non connecté, le prêteur de la réservation ou un tiers
  - **When** il tente de déposer un avis pour cette réservation
  - **Then** l'avis est refusé.
- **AC-02.4**
  - **Given** une note absente, non entière ou hors de l'intervalle de 1 à 5
  - **When** l'emprunteur soumet son avis
  - **Then** l'avis est refusé et aucune réputation n'est modifiée.

### US-03 — Consulter la réputation sur une annonce

En tant que personne qui consulte une annonce, je veux voir la note moyenne et le nombre d'avis du prêteur afin de décider plus sereinement si je souhaite réserver.

- **AC-03.1**
  - **Given** une annonce dont le prêteur a reçu des avis
  - **When** une personne connectée ou non consulte l'annonce
  - **Then** elle voit la note moyenne du prêteur et le nombre d'avis ayant contribué à cette moyenne.
- **AC-03.2**
  - **Given** un prêteur qui n'a encore reçu aucun avis
  - **When** une personne consulte l'une de ses annonces
  - **Then** elle voit clairement qu'aucune réputation n'est encore établie, sans note moyenne trompeuse.
- **AC-03.3**
  - **Given** une annonce qui n'existe pas
  - **When** une personne tente de consulter sa réputation
  - **Then** aucune réputation n'est affichée pour cette annonce.

## 5. Hors périmètre

- Notation de l'emprunteur par le prêteur ou évaluation réciproque.
- Modification ou suppression d'un avis après son envoi.
- Modération, signalement, contestation d'avis, masquage manuel et sanctions.
- Droit de réponse du prêteur.
- Évaluations distinctes du matériel et du comportement : un avis global par réservation.
- Vérification d'identité, messagerie entre utilisateurs et pièces jointes ou photos dans les avis.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Ajouter une entité d'avis liée à une réservation, avec une contrainte d'unicité par réservation, une note entière contrainte entre 1 et 5, un commentaire optionnel et une date de création. Ajouter une migration Alembic. Le statut `terminee` est déjà autorisé par la contrainte des réservations; aucun stockage d'avis n'existe. |
| Modèle métier (règles, où elles sont vérifiées) | Ajouter les règles de clôture par le seul propriétaire du matériel, uniquement pour une réservation active; autoriser un avis du seul emprunteur d'une réservation terminée; empêcher le doublon et l'altération après publication. Porter ces règles dans les services. |
| API (routes, codes de statut) | Ajouter une opération authentifiée de clôture, une opération authentifiée de création d'avis et une lecture publique de la réputation. Étendre le schéma de lecture de réservation pour reconnaître `terminee`. Les routes actuelles de réservation exigent toutes un JWT; les lectures d'annonce sont publiques. Prévoir les réponses adaptées aux erreurs de droits, d'absence, d'état, de doublon et de validation, ainsi qu'une réponse de création. |
| Autorisation (qui a le droit de quoi) | La clôture est réservée au propriétaire du matériel; le dépôt d'avis à l'emprunteur associé et authentifié; la consultation de la note moyenne et du nombre d'avis est publique. L'identité de l'acteur doit venir du JWT, jamais du corps de la requête. |
| Frontend (écrans, formulaires) | Sur le détail d'annonce, afficher publiquement la réputation du prêteur. Pour le propriétaire, proposer la clôture d'une réservation active. Pour l'emprunteur, afficher le formulaire de note après clôture, puis l'avis publié sans action de modification ou suppression. Le détail d'annonce actuel liste les réservations pour les utilisateurs authentifiés et n'a ni action de clôture ni avis. |
| Prérequis absents de l'existant | Aucun service ni parcours d'interface ne clôture actuellement un prêt. Le schéma de lecture des réservations n'accepte que `active` et `annulee`, alors que le modèle et la base acceptent déjà `terminee`. Aucun modèle, schéma, dépôt, service, route ou écran d'avis/réputation n'existe. Il faut donc livrer le flux de clôture avec la réputation, et non supposer qu'il est déjà disponible. |

### 6.2. Risques

- **Sécurité :** sans modération dans le MVP, les commentaires peuvent être abusifs. Limiter la contribution aux emprunteurs de prêts clôturés et garantir l'unicité par réservation réduit les avis sans transaction, mais ne supprime pas le risque de contenu préjudiciable.
- **Données existantes :** les réservations historiques sont principalement actives ou annulées et aucun historique de clôture validé n'est disponible. Ne pas convertir automatiquement les réservations existantes en prêts terminés; elles ne doivent pas ouvrir le droit à un avis sans clôture explicite. La suppression en cascade éventuelle d'une annonce ou d'un utilisateur peut aussi affecter les avis et la réputation; la règle de conservation reste à décider.
- **Performance :** calculer moyenne et nombre par prêteur dans une requête d'agrégation adaptée, notamment si l'information est ajoutée aux listes d'annonces; éviter un calcul séparé pour chaque annonce. Un index sur les avis par prêteur ou via la réservation pourra être nécessaire selon la requête retenue.

### 6.3. Taille estimée

**M** — Le MVP implique un nouveau cycle de vie (clôture), des avis persistés et immuables, des règles d'autorisation, une migration, une lecture publique agrégée, et des changements coordonnés au backend et au frontend. Le statut de prêt terminé existe déjà dans le modèle de données, ce qui réduit une partie du travail.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Affichage des commentaires sur l'annonce | Afficher les commentaires avec chaque avis; plus de contexte, mais davantage de surface pour les abus sans modération. | N'afficher que la note moyenne et le nombre d'avis; MVP plus simple et moins exposé. | **Option B** — N'afficher que la note moyenne et le nombre d'avis sur l'annonce (les commentaires restent stockés en base). Cela suffit pour tester l'hypothèse de confiance tout en limitant l'exposition aux abus sans modération dans le MVP. |
| Conservation des avis après suppression d'un compte ou d'une annonce | Conserver les avis et leur contribution à la réputation, éventuellement sous une identité anonymisée. | Supprimer les avis liés et recalculer la réputation, au prix d'une perte d'historique. | **Option B** — Supprimer en cascade les avis liés à la réservation supprimée et recalculer la réputation à la lecture. Plus simple et cohérent avec le cycle de vie actuel des réservations sans gestion d'anonymisation dans le MVP. |
| Présentation de la note moyenne | Afficher une précision décimale fixe, simple à lire et comparer. | Afficher davantage de décimales ou une valeur non arrondie, plus précise mais moins lisible. | **Option A** — Arrondir la note moyenne à 1 décimale (ex. `4.5 / 5`), plus lisible et directement comparable sur une fiche annonce. |

## 8. MVP et itérations suivantes

- **MVP :** US-01, US-02 et US-03; clôture explicite par le prêteur, un avis immuable par réservation terminée, note de 1 à 5 avec commentaire facultatif, et affichage public de la note moyenne et du nombre d'avis sur les annonces du prêteur.
- **V2 :** traiter les choix d'affichage des commentaires et de présentation de la moyenne; possibilité d'ajouter un droit de réponse si le besoin est confirmé.
- **Plus tard / backlog :** modération, signalement et contestation; notation réciproque; évaluation séparée du matériel; fonctionnalités d'identité, de messagerie ou de pièces jointes.

## 9. Questions ouvertes

- Les commentaires facultatifs sont-ils publics, ou le MVP n'affiche-t-il que la moyenne et le nombre d'avis ?
- Quelle règle appliquer à la conservation des avis si un utilisateur ou une annonce est supprimé ?
- Quelle précision utiliser pour l'affichage de la note moyenne ?
- Quelles sont la valeur de référence, la fenêtre de mesure et la cible souhaitée pour le taux de réservation et l'hésitation déclarée ?
