# Mon espace

**Statut : validée**

## 1. Le problème

Un utilisateur doit aujourd'hui passer par différentes pages pour retrouver ses annonces et les réservations liées, ou ses propres réservations en tant qu'emprunteur. Il ne dispose pas d'un espace personnel regroupant ces informations et les actions déjà disponibles sur les prêts.

- **Signal :** besoin utilisateur fourni pour cette fonctionnalité ; aucune mesure ou donnée d'usage n'a été communiquée.

## 2. L'hypothèse et la métrique

Si GearShare regroupe dans un espace accessible depuis la navigation les annonces et réservations propres à un utilisateur connecté, avec les actions pertinentes selon son rôle et l'état du prêt, alors cet utilisateur retrouvera et gérera plus facilement son activité.

- **Métrique proposée :** taux de consultation aboutie de l'espace parmi les utilisateurs connectés qui le visitent.
- **À établir avant lancement :** disponibilité d'une mesure de fréquentation et valeur de référence ; aucun objectif chiffré n'a été fourni.

## 3. Les utilisateurs concernés

- **Utilisateur connecté en tant que prêteur :** retrouver ses annonces publiées, les réservations associées et clôturer un prêt actif.
- **Utilisateur connecté en tant qu'emprunteur :** retrouver ses réservations, leur statut, annuler une réservation active et accéder à l'avis après un prêt terminé.
- **Visiteur non connecté :** ne peut pas accéder à cet espace et doit être redirigé vers la route de connexion existante `/connexion`.

## 4. User stories et critères d'acceptation

### US-01 — Accéder à son espace

En tant qu'utilisateur connecté, je veux accéder à « Mon espace » depuis la barre de navigation afin de retrouver mon activité sur GearShare en un seul endroit.

- **AC-01.1**
  - **Given** un utilisateur connecté
  - **When** il choisit « Mon espace » dans la navigation
  - **Then** il consulte une page contenant une section « Mes annonces » et une section « Mes réservations ».
- **AC-01.2**
  - **Given** un visiteur non connecté
  - **When** il tente d'accéder à « Mon espace »
  - **Then** il est redirigé vers `/connexion` et ne voit aucune donnée personnelle.
- **AC-01.3**
  - **Given** un utilisateur connecté qui n'a publié aucune annonce
  - **When** il consulte « Mon espace »
  - **Then** la section « Mes annonces » affiche un message explicite d'absence d'annonce et un lien vers la création d'annonce.
- **AC-01.4**
  - **Given** un utilisateur connecté qui n'a effectué aucune réservation
  - **When** il consulte « Mon espace »
  - **Then** la section « Mes réservations » affiche un message explicite d'absence de réservation comme emprunteur et un lien vers le catalogue.

### US-02 — Consulter ses annonces et les prêts associés

En tant que prêteur connecté, je veux voir mes annonces publiées et leurs réservations afin de suivre les prêts de mon matériel.

- **AC-02.1**
  - **Given** un prêteur connecté qui possède des annonces
  - **When** il consulte la section « Mes annonces »
  - **Then** chaque annonce lui appartenant est présentée avec ses réservations associées et le statut de chacune.
- **AC-02.2**
  - **Given** une réservation active associée à une annonce du prêteur connecté
  - **When** il consulte cette réservation
  - **Then** l'action existante de clôture du prêt lui est proposée.
- **AC-02.3**
  - **Given** une annonce ou une réservation appartenant à un autre utilisateur, ou une réservation qui n'est plus active
  - **When** l'utilisateur tente de la consulter comme sienne ou de clôturer le prêt
  - **Then** ses données ne sont pas présentées comme les siennes et la clôture est refusée.

### US-03 — Suivre ses réservations d'emprunteur

En tant qu'emprunteur connecté, je veux retrouver mes réservations, leur statut et les actions qui s'y appliquent afin de suivre mes prêts.

- **AC-03.1**
  - **Given** un emprunteur connecté qui a effectué des réservations
  - **When** il consulte la section « Mes réservations »
  - **Then** chacune de ses réservations est présentée avec son statut.
- **AC-03.2**
  - **Given** une réservation active de l'emprunteur connecté
  - **When** il consulte cette réservation
  - **Then** l'action existante d'annulation lui est proposée.
- **AC-03.3**
  - **Given** un prêt terminé de l'emprunteur connecté
  - **When** il consulte cette réservation
  - **Then** un lien vers la page détail de l'annonce lui permet de déposer un avis s'il n'en a pas encore déposé, ou de consulter son avis existant.
- **AC-03.4**
  - **Given** une réservation appartenant à un autre emprunteur, ou une réservation annulée ou terminée
  - **When** l'utilisateur tente de l'afficher comme sienne ou d'annuler une réservation qui n'est plus active
  - **Then** les données ne lui sont pas présentées comme les siennes et l'annulation est refusée.

## 5. Hors périmètre

- Modifier ou supprimer une annonce depuis « Mon espace ».
- Modifier les informations du profil utilisateur.
- Afficher des statistiques avancées ou des graphiques d'activité.
- Ajouter des fonctionnalités métier de réservation, de clôture ou d'avis au-delà de l'accès aux actions existantes.
- Modifier le schéma de la base de données ou créer de nouvelles routes API.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun changement de schéma ni migration attendu. Les modèles existants relient les annonces à leur propriétaire et les réservations à un emprunteur et à une annonce. |
| Modèle métier (règles, où elles sont vérifiées) | Réutiliser les règles existantes : clôture réservée au propriétaire de l'annonce pour une réservation active ; annulation réservée à l'emprunteur ou au propriétaire selon les règles actuelles, et possible uniquement tant que la réservation est active ; avis accessible à l'emprunteur pour un prêt terminé. Toute sélection de données personnelles doit être limitée à l'utilisateur authentifié côté serveur. |
| API (routes, codes de statut) | Réutiliser `GET /auth/me`, `GET /items` et `GET /reservations`, sans créer de nouvelle route. Ajouter un filtre personnel à `GET /items` calculé à partir du JWT et un filtre personnel à `GET /reservations` qui couvre les rôles d'emprunteur et de propriétaire. Ajouter `borrower_id` à `ReservationRead` pour distinguer les réservations dans les sections ; `ItemRead` expose déjà `owner_id`. Les actions existantes restent portées par `PATCH /reservations/{id}`, `PATCH /reservations/{id}/cloturer` et les opérations d'avis sous `/reservations/{id}/avis`. |
| Autorisation (qui a le droit de quoi) | Page réservée aux utilisateurs connectés. Les filtres personnels sont calculés côté serveur à partir de l'utilisateur authentifié ; le frontend ne choisit pas l'identité à filtrer. Conserver les vérifications existantes du backend pour clôture, annulation et avis. |
| Frontend (écrans, formulaires) | Ajouter la page `GET /mon-espace`, son lien dans la navigation lorsque le cookie de session est présent, les deux sections et leurs états vides. Réutiliser les actions existantes pour clôturer et annuler ; fournir un lien vers `/items/{item_id}` pour déposer ou consulter l'avis. Rediriger les visiteurs vers `/connexion`. |
| Prérequis absents de l'existant | La page et le lien « Mon espace » n'existent pas. `GET /auth/me` existe mais n'a pas de méthode correspondante dans le client API du frontend. `ItemRead` expose déjà `owner_id`, mais `GET /items` ne filtre pas les annonces de l'utilisateur connecté. `ReservationRead` n'expose pas `borrower_id` et `GET /reservations` ne propose pas de filtre personnel. Les contrats des routes existantes doivent donc être adaptés côté serveur ; le filtrage côté navigateur seul ne suffit pas. Les listes sont paginées, aussi le frontend doit charger toutes les pages nécessaires. Aucune migration n'est requise. La route de connexion existante `/connexion` est retenue, sans alias `/login`. |

### 6.2. Risques

- **Sécurité :** les listes actuelles ne sont pas isolées par utilisateur. Filtrer les résultats uniquement dans le frontend exposerait des données d'autres utilisateurs et ne constitue pas un contrôle d'accès. Les lectures doivent être limitées côté backend à partir du JWT validé.
- **Données existantes :** les réservations ont trois états (`active`, `annulee`, `terminee`) et les avis sont associés aux réservations. Prévoir l'état sans données et la pagination pour que les historiques plus longs que la limite actuelle ne disparaissent pas de l'espace.
- **Double rôle :** chaque section filtre selon son propre rôle. Si l'utilisateur est propriétaire de l'annonce et emprunteur de la réservation, celle-ci apparaît dans les deux sections.
- **Performance :** charger les réservations séparément pour chaque annonce pourrait multiplier les appels. Préférer des lectures paginées avec filtrage utilisateur côté serveur, puis associer les réservations aux annonces en évitant les appels répétés.

### 6.3. Taille estimée

**M** — La page et la navigation sont limitées en portée, mais la filtration sécurisée des listes existantes, la pagination, les liens d'avis et les comportements d'accès requièrent des changements coordonnés au frontend et aux API existantes. Aucun changement de schéma n'est prévu.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Filtrer les annonces et réservations personnelles | Ajouter des filtres d'appartenance aux lectures API existantes, calculés côté serveur à partir du JWT ; résultats plus sûrs et moins volumineux, avec un ajustement des contrats existants. | Charger les listes générales puis filtrer dans le frontend ; moins de logique de filtrage côté API, mais charge accrue et données d'autres utilisateurs transmises au navigateur. | **Option A retenue.** Les lectures personnalisées sont filtrées côté serveur. |
| Destination de la redirection d'un visiteur | Respecter `/login` tel qu'indiqué dans le besoin, en ajoutant un alias ou en l'alignant sur la connexion existante ; respecte l'URL demandée mais implique une adaptation. | Rediriger vers `/connexion`, page de connexion actuellement disponible ; réutilise le parcours existant. | **Option B retenue.** Aucun alias `/login` n'est ajouté. |
| Accès au dépôt ou à la consultation d'un avis | Afficher un lien vers la page de détail de l'annonce, où le parcours d'avis existe déjà ; réutilise l'interface actuelle mais ajoute une étape. | Fournir l'accès au parcours de l'avis directement depuis « Mon espace » ; accès plus direct mais nécessite d'intégrer ou réutiliser les contrôles d'avis sur cette page. | **Option A retenue.** Le lien mène à `/items/{item_id}`. |
| Réservation correspondant aux deux rôles de l'utilisateur | Afficher la réservation uniquement dans une section. | Filtrer chaque section indépendamment selon le rôle de l'utilisateur. | **Option B retenue.** Une réservation dont les deux identifiants de rôle correspondent apparaît dans les deux sections. |

## 8. MVP et itérations suivantes

- **MVP :** US-01, US-02 et US-03 ; entrée de navigation pour les utilisateurs connectés, affichage paginé des annonces et réservations propres à l'utilisateur, états vides avec liens utiles, actions existantes de clôture et d'annulation et accès aux avis via le détail de l'annonce.
- **V2 :** aucune itération définie à ce stade ; les statistiques avancées demeurent hors périmètre.
- **Plus tard / backlog :** à définir selon les retours après lancement, sans préjuger d'une extension de la portée de cette fonctionnalité.

## 9. Questions ouvertes

- Quelle valeur de référence et quelle cible retenir pour mesurer la consultation aboutie de la page ? Cette question de mesure ne bloque pas la réalisation du MVP.
