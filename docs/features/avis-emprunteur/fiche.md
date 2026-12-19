# Avis emprunteur — réputation après clôture

**Statut : validé**

## 1. Le problème

Les prêteurs disposent d'éléments sur les emprunteurs avant une réservation, mais pas d'un historique vérifiable de leur comportement sur les prêts réellement effectués. Après un prêt clôturé, ils ne peuvent pas partager leur expérience ni retrouver une réputation fiable de l'emprunteur dans leur espace personnel.

Sans ce retour, un prêteur doit prendre une décision de confiance avec moins d'information qu'après un avis réciproque, tandis que les emprunteurs fiables n'ont aucun moyen de faire apparaître leur sérieux au fil des réservations.

## 2. L'hypothèse et la métrique

Si le prêteur peut noter l'emprunteur après la clôture d'un prêt et retrouver sa réputation dans « Mon espace », alors il disposera d'informations plus pertinentes avant d'accepter une réservation future.

- **Métrique principale :** taux de réservation acceptée par les prêteurs ayant consulté la réputation de l'emprunteur, comparé aux prêteurs qui consultent une réservation sans avis.
- **Métrique complémentaire :** part des prêts clôturés pour lesquels le prêteur a laissé un avis.
- **À établir avant lancement :** valeurs de référence, fenêtre de mesure et objectifs de progression ; aucune valeur cible n'a été fournie.

## 3. Les utilisateurs concernés

- **Prêteur connecté :** noter l'emprunteur après la clôture du prêt concerné, puis consulter sa réputation et ses commentaires dans « Mon espace ».
- **Emprunteur :** voir sa réputation construite progressivement à partir des avis prêteur reçus sur ses prêts, consultable par les prêteurs dans « Mon espace », sans vue dédiée ajoutée dans son propre espace pour cette fonctionnalité.
- **Visiteur non connecté :** ne peut pas consulter ni déposer un avis emprunteur dans « Mon espace ».
- **GearShare :** garantir qu'un avis emprunteur est lié à une réservation terminée, à son prêteur et à son emprunteur, sans modifier le parcours existant d'avis de l'emprunteur envers le prêteur.

## 4. User stories et critères d'acceptation

### US-01 — Déposer un avis sur l'emprunteur après clôture

En tant que prêteur, je veux noter l'emprunteur après la clôture de son prêt afin de partager mon expérience et contribuer à sa réputation.

- **AC-01.1**
  - **Given** un prêteur authentifié propriétaire du matériel et une réservation terminée dont cet emprunteur est l'emprunteur
  - **When** il soumet une note entière de 1 à 5 avec un commentaire facultatif
  - **Then** un avis emprunteur unique est enregistré pour cette réservation ; un commentaire composé uniquement d'espaces blancs est traité comme absent, et l'avis ne peut plus être modifié ni supprimé par l'utilisateur.
- **AC-01.2**
  - **Given** un visiteur non connecté
  - **When** il tente de déposer un avis emprunteur
  - **Then** l'avis est refusé et aucune réputation n'est créée.
- **AC-01.3**
  - **Given** un utilisateur authentifié qui n'est pas le prêteur propriétaire du matériel de la réservation
  - **When** cet utilisateur tente de déposer l'avis emprunteur
  - **Then** l'avis est refusé.
- **AC-01.4**
  - **Given** une réservation active, annulée ou inexistante
  - **When** le prêteur tente de déposer un avis emprunteur
  - **Then** l'avis est refusé.
- **AC-01.5**
  - **Given** une réservation terminée pour laquelle le prêteur a déjà publié un avis emprunteur
  - **When** ce prêteur tente d'en déposer un second
  - **Then** le second avis est refusé et seul le premier avis est conservé.
- **AC-01.6**
  - **Given** une tentative de dépôt sans note, avec une note non entière ou avec une note extérieure à 1..5
  - **When** le prêteur soumet l'avis emprunteur
  - **Then** l'avis est refusé et aucune réputation n'est modifiée.

### US-02 — Afficher la réputation de l'emprunteur dans « Mon espace »

En tant que prêteur, je veux consulter la réputation de l'emprunteur depuis « Mon espace » afin de prendre une décision plus sereine avant un prêt.

- **AC-02.1**
  - **Given** un prêteur authentifié consultant une réservation portant sur l'une de ses annonces, active ou terminée, pour un emprunteur qui a déjà reçu des avis emprunteur
  - **When** il consulte « Mon espace »
  - **Then** il voit la moyenne arrondie à une décimale, le nombre d'avis ayant contribué à cette moyenne et tous les commentaires reçus par cet emprunteur dans des avis avec commentaire, du plus récent au plus ancien, sans pagination ni donnée privée des autres prêteurs.
- **AC-02.2**
  - **Given** un prêteur authentifié consultant un emprunteur qui n'a encore reçu aucun avis emprunteur
  - **When** il consulte « Mon espace »
  - **Then** une indication explicite indique l'absence d'avis, sans moyenne trompeuse.
- **AC-02.3**
  - **Given** un visiteur non connecté ou un utilisateur qui consulte une réservation ne lui appartenant pas
  - **When** il tente d'accéder à cette réputation dans « Mon espace »
  - **Then** la réputation et les commentaires ne lui sont pas présentés.
- **AC-02.4**
  - **Given** un prêteur qui consulte une réservation annulée ou encore active
  - **When** il recherche une réputation à partir de cette réservation
  - **Then** aucune action de dépôt d'avis emprunteur n'est proposée.

## 5. Hors périmètre

- Modification ou suppression d'un avis emprunteur après son envoi.
- Réponse d'un emprunteur à un avis reçu.
- Modération des avis, signalement, contestation, masquage manuel et sanctions.
- Page de profil public dédiée à la réputation d'un emprunteur.
- Notifications e-mail liées à la réception ou au dépôt d'un avis.
- Affichage public ou général de la réputation emprunteur hors de « Mon espace ».
- Évaluations distinctes du matériel, de la ponctualité ou d'autres critères : un avis global par réservation.
- Toute modification du comportement existant de l'avis déposé par l'emprunteur sur le prêteur.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
| --- | --- |
| Base de données (tables, contraintes, migration) | Ajouter une nouvelle entité d'avis emprunteur liée à une réservation, distincte des avis existants emprunteur-vers-prêteur. Prévoir une note entière obligatoire contrainte entre 1 et 5, un commentaire optionnel, une date de création, une clé étrangère vers la réservation avec suppression en cascade et une unicité par réservation. Ajouter une migration Alembic. |
| Modèle métier (règles, où elles sont vérifiées) | Les règles doivent être portées dans les services : seul le propriétaire du matériel peut déposer l'avis ; la réservation doit être terminée ; l'emprunteur est celui associé à la réservation ; un seul avis emprunteur existe par réservation ; aucune mise à jour ou suppression utilisateur n'est autorisée. La clôture existante reste le seul passage vers le statut terminé. |
| API (routes, codes de statut) | Étendre les opérations existantes autour des réservations avec une création et une lecture réservées au prêteur concerné, puis une lecture de réputation emprunteur pour les écrans de « Mon espace ». Prévoir des contrats distincts des avis emprunteur-vers-prêteur afin de ne pas changer leur cheminement ni leurs autorisations existants. Les erreurs doivent couvrir absence, état, droits, doublon et validation. |
| Autorisation (qui a le droit de quoi) | Le dépôt est réservé au propriétaire du matériel identifié depuis le jeton courant. La consultation détaillée est limitée au prêteur concerné et à la réservation propre à ses annonces ; l'emprunteur concerné ne reçoit pas une nouvelle interface de réponse. La réputation agrégée reste visible uniquement dans « Mon espace » pour les prêteurs intéressés. |
| Frontend (écrans, formulaires) | Ajouter dans « Mon espace », dans la liste des réservations associées au prêteur, une action de notation après clôture, avec note entière obligatoire et commentaire optionnel, puis l'avis publié sans action de modification ou suppression. Afficher également la moyenne à une décimale, le nombre d'avis ou l'indication d'absence, ainsi que les commentaires associés au prêteur. Aucun changement n'est prévu sur le formulaire existant de l'avis emprunteur-vers-prêteur. |
| Prérequis absents de l'existant | Aucun avis ni contrat n'existe aujourd'hui pour le sens prêteur-vers-emprunteur. L'entité `Avis` existante porte déjà les avis emprunteur-vers-prêteur avec unicité par réservation ; un modèle séparé évite de mélanger les deux sens. « Mon espace » affiche déjà les annonces et réservations du prêteur, mais ne charge ni la réputation emprunteur, ni les avis prêts à déposer ou déjà publiés dans ce sens. |

### 6.2. Risques

- **Sécurité :** des commentaires peuvent être abusifs ; limiter leur dépôt aux prêteurs concernés et aux prêts terminés réduit les faux avis, sans modération intégrée.
- **Données existantes :** les avis existants devront rester associés au sens emprunteur-vers-prêteur ; une migration ne doit pas les requalifier ni leur appliquer rétroactivement les nouvelles règles. Les réservations historiques terminées pourront ouvrir un avis emprunteur, sans conversion automatique supplémentaire.
- **Performance :** la moyenne doit être agrégée par emprunteur et chargée avec le lot des réservations de « Mon espace », plutôt que recalculée par appel individuel pour chaque emprunteur.

### 6.3. Taille estimée

**M** — Un nouveau flux persistant et immuable, des règles d'autorisation, une agrégation de réputation, une migration et des écrans « Mon espace » sont nécessaires, tout en réutilisant le cycle de clôture et les listes personnelles existantes.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
| --- | --- | --- | --- |
| Modélisation des deux sens d'avis | Créer une nouvelle entité dédiée aux avis prêteur-vers-emprunteur sans modifier l'entité existante emprunteur-vers-prêteur. | Généraliser l'entité actuelle avec une direction, un auteur et un destinataire. | **Option A** — Cette séparation protège le comportement existant des avis emprunteur-vers-prêteur tout en ajoutant le sens inverse de façon explicite. |
| Délai maximal de dépôt | Autoriser le dépôt sans limite de temps tant que la réservation reste terminée. | Autoriser le dépôt uniquement pendant une fenêtre limitée après la clôture. | **Option A** — Aucun délai ne bloque les prêteurs retardataires et une réservation déjà terminée reste éligible sans effet sur les autres avis. |
| Emplacement de la réputation emprunteur | L'afficher uniquement dans « Mon espace » pour les prêteurs. | L'afficher aussi sur une fiche publique ou sur les annonces. | **Option A** — Cette portée limitée aide les prêteurs à décider dans leur espace sans créer de profil public ni exposer inutilement l'emprunteur. |
| Présentation des commentaires | Afficher tous les commentaires reçus par l'emprunteur dans « Mon espace » au prêteur concerné, du plus récent au plus ancien. | Ne conserver que la note moyenne et le nombre d'avis. | **Option A** — Les commentaires donnent du contexte aux avis vérifiés tout en restant limités aux prêteurs dans « Mon espace ». |
| Présentation de la moyenne | Arrondir à une décimale. | Afficher une valeur entière ou un nombre brut non arrondi. | **Option A** — Une décimale offre une lecture précise mais simple pour comparer les réputations emprunteur. |

## 8. MVP et itérations suivantes

- **MVP :** US-01 et US-02 ; dépôt limité au prêteur propriétaire après clôture, note entière de 1 à 5, commentaire facultatif, unicité et immutabilité par réservation, moyenne à une décimale et nombre d'avis dans « Mon espace », indication d'absence d'avis.
- **Itération suivante :** aucun ajout fonctionnel identifié ; arbitrage éventuel sur le délai de dépôt, la présentation des commentaires ou l'extension de l'affichage.
- **Plus tard / backlog :** modification ou suppression, réponse, modération, signalement, profil public, notifications e-mail et autres critères d'évaluation.

## 9. Questions ouvertes

- Quelle valeur de référence, quelle fenêtre de mesure et quel objectif retenir pour le taux d'acceptation après consultation de la réputation ?
- **Tranchée :** un emprunteur peut cumuler plusieurs avis sur plusieurs réservations, mais jamais plusieurs avis prêteur sur une même réservation ; tous les commentaires de cet emprunteur sont affichés dans « Mon espace » du plus récent au plus ancien, sans pagination.
- **Tranchée :** les réservations déjà au statut terminé permettent immédiatement le dépôt d'un avis emprunteur, y compris celles terminées avant la mise en production.
