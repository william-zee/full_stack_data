# Plan d'implémentation — Mon espace

## 1. Rappel du périmètre

- **User stories couvertes :** US-01, US-02 et US-03 pour le MVP.
- **Hors plan :** édition/suppression d'annonce, modification de profil, statistiques avancées et graphiques.
- **Contraintes :** aucun changement du schéma de base ni migration ; aucune nouvelle route API.
- **Décisions retenues :**
  - Les visiteurs sont redirigés vers la route existante `/connexion`.
  - Le dépôt et la consultation d'un avis passent par `/items/{item_id}`.
  - Les sections sont filtrées indépendamment selon le rôle ; une réservation peut apparaître dans les deux sections.

## 2. Décisions techniques

- `GET /items?mine=true` filtre les annonces avec l'identité du JWT courant. Sans le filtre, l'accès public existant est conservé.
- `GET /reservations?mine=true` renvoie les réservations où l'utilisateur authentifié est emprunteur ou propriétaire de l'annonce. Sans `mine=true`, le comportement existant, notamment le filtre par `item_id`, est conservé.
- Ajouter `borrower_id` à `ReservationRead`. `ItemRead` expose déjà `owner_id`.
- Le frontend valide son cookie avec `GET /auth/me` et répartit les résultats à partir de l'identifiant confirmé par l'API.
- Parcourir les listes par pages de 100 jusqu'à obtenir une page incomplète ; ne pas assimiler une erreur API à une liste vide.
- Ajouter un retour vers `/mon-espace` pour les actions déclenchées depuis cette page. N'accepter que cette destination de retour explicitement, en conservant le retour actuel au détail pour les autres formulaires.
- Aucune migration n'est nécessaire : `borrower_id` existe déjà dans le modèle de réservation.

## 3. Étapes

### Étape 1 — Filtrer les annonces personnelles côté API

**Objectif :** permettre au frontend de charger les annonces de l'utilisateur courant sans modifier l'accès public à la liste générale.

**Fichiers touchés :**

- `backend/app/api/deps.py`
- `backend/app/routers/items.py`
- `backend/app/services/item.py`
- `backend/app/repositories/item.py`
- `backend/tests/test_items.py`

**Changements :**

- Ajouter une dépendance d'authentification optionnelle pour préserver l'appel public et valider tout jeton transmis.
- Ajouter `mine: bool = false` à `GET /items`. Si `mine=true`, exiger un utilisateur valide et utiliser son identifiant fourni par `CurrentUser`, jamais un identifiant d'utilisateur fourni par le client.
- Transmettre l'identifiant propriétaire au service puis filtrer dans le repository avant pagination.
- Garder `ItemRead.owner_id` et les paramètres publics existants.
- Assurer un ordre stable par identifiant pour les pages successives.

**Tests à écrire :**

- `test_ac_02_1_liste_items_mine_retourne_uniquement_les_annonces_du_proprietaire` : Alice et Bob ne reçoivent chacun que leurs annonces.
- `test_ac_02_3_liste_items_mine_exige_un_utilisateur_authentifie` : un appel anonyme avec `mine=true` échoue en `401`.
- `test_liste_items_publique_conserve_son_comportement` : la liste sans filtre reste publique.

**Critères d'acceptation couverts :** AC-02.1, AC-02.3.

**Vérification :**

```bash
docker compose run --rm backend pytest tests/test_items.py
```

### Étape 2 — Filtrer les réservations personnelles

**Objectif :** fournir une liste paginée des réservations liées à l'utilisateur et permettre au frontend de distinguer les rôles.

**Fichiers touchés :**

- `backend/app/schemas/reservation.py`
- `backend/app/routers/reservations.py`
- `backend/app/services/reservation.py`
- `backend/app/repositories/reservation.py`
- `backend/tests/test_reservations.py`

**Changements :**

- Ajouter `borrower_id` à `ReservationRead`, sans modifier le modèle ni la base.
- Ajouter `mine: bool = false` à `GET /reservations`. La route exige déjà un JWT valide.
- Pour `mine=true`, filtrer côté repository les réservations où `borrower_id` est l'utilisateur courant ou l'annonce associée lui appartient. Appliquer le filtre avant `skip`/`limit` et stabiliser l'ordre par identifiant.
- Garder le comportement existant de `item_id` lorsque `mine` n'est pas demandé.
- Une réservation correspondant aux deux rôles n'est renvoyée qu'une fois par l'API ; le frontend l'affichera dans les deux sections.

**Tests à écrire :**

- `test_ac_03_1_liste_reservations_mine_retourne_celles_de_l_emprunteur` : la lecture personnelle inclut les réservations de l'emprunteur et expose `borrower_id`.
- `test_ac_02_1_liste_reservations_mine_inclut_les_reservations_des_annonces_du_proprietaire` : le propriétaire reçoit les réservations de ses annonces.
- `test_ac_02_3_et_03_4_liste_reservations_mine_exclut_les_tiers` : un tiers ne reçoit pas les réservations d'autrui.
- `test_reservation_mine_ne_duplique_pas_une_reservation_avec_deux_roles` : un enregistrement satisfaisant les deux conditions reste unique dans la réponse API.
- `test_liste_reservations_sans_mine_conserve_les_filtres_existants` : la lecture par annonce demeure compatible.

**Critères d'acceptation couverts :** AC-02.1, AC-02.3, AC-03.1, AC-03.4.

**Vérification :**

```bash
docker compose run --rm backend pytest tests/test_reservations.py
```

### Étape 3 — Compléter le client API frontend

**Objectif :** exposer les appels d'identité et les lectures personnelles paginées au frontend.

**Fichiers touchés :**

- `frontend/app/api_client.py`
- `frontend/tests/test_api_client.py`

**Changements :**

- Ajouter `get_current_user(token)` pour appeler `GET /auth/me` avec le bearer token.
- Étendre `list_items` pour transmettre `mine`, `skip`, `limit` et le token quand nécessaire, sans changer l'appel public existant.
- Étendre `list_reservations` pour permettre une lecture personnelle sans `item_id`, tout en gardant les appels existants par annonce.
- Laisser les erreurs de l'API remonter par `ApiError`.

**Tests à écrire :**

- `test_current_user_envoie_le_bearer_token_vers_auth_me`.
- `test_liste_items_mine_transmet_filtre_et_pagination`.
- `test_liste_reservations_mine_transmet_filtre_et_pagination`.
- Conserver les assertions sur les appels historiques.

**Critères d'acceptation couverts :** prérequis aux AC-01.1 à AC-03.4.

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests -p "test_api_client.py"
```

### Étape 4 — Créer la route, la navigation et le template

**Objectif :** rendre l'espace accessible aux utilisateurs connectés et afficher leurs deux listes, états vides compris.

**Fichiers touchés :**

- `frontend/app/routers/mon_espace.py`
- `frontend/app/main.py`
- `frontend/app/templates/mon_espace.html`
- `frontend/app/templates/base.html`
- `frontend/tests/test_mon_espace_flow.py`

**Changements :**

- Ajouter `GET /mon-espace`. Sans cookie, rediriger en `303` vers `/connexion?suivant=/mon-espace` sans charger les données.
- Avec cookie, appeler `/auth/me` avant les filtres personnels. Une session expirée utilise la gestion existante des `401`.
- Charger toutes les pages de `GET /items?mine=true` et `GET /reservations?mine=true`.
- Associer les réservations aux annonces personnelles par `item_id`. Constituer la liste emprunteur uniquement avec `borrower_id == user.id`.
- Passer explicitement toutes les variables utilisées au template afin de respecter `StrictUndefined`.
- Pour une section vide, afficher un message explicite et un lien respectivement vers `/items/new` ou `/items`.
- Ajouter « Mon espace » dans la navigation lorsque le cookie `access_token` est présent.

**Tests à écrire :**

- `test_ac_01_1_mon_espace_affiche_les_deux_sections`.
- `test_ac_01_2_visiteur_est_redirige_vers_connexion_sans_donnees`.
- `test_ac_01_3_section_annonces_vide_affiche_message_et_lien_creation`.
- `test_ac_01_4_section_reservations_vide_affiche_message_et_lien_catalogue`.
- `test_ac_02_1_annonces_affichent_reservations_associees_et_statuts`.
- `test_ac_03_1_reservations_emprunteur_filtrees_par_borrower_id`.
- `test_reservation_double_role_figure_dans_les_deux_sections`.
- `test_navigation_mon_espace_est_visible_seulement_avec_cookie`.
- `test_mon_espace_charge_les_pages_suivantes`.
- `test_session_invalide_est_redirigee_vers_connexion`.

**Critères d'acceptation couverts :** AC-01.1 à AC-01.4, AC-02.1 et AC-03.1.

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests -p "test_mon_espace_flow.py"
```

### Étape 5 — Réutiliser les actions existantes

**Objectif :** proposer les actions prévues par rôle et statut, sans remplacer les contrôles d'autorisation du backend.

**Fichiers touchés :**

- `frontend/app/templates/mon_espace.html`
- `frontend/app/routers/reservations.py`
- `frontend/tests/test_mon_espace_flow.py`
- `frontend/tests/test_reviews_flow.py`

**Changements :**

- Dans « Mes annonces », afficher la clôture uniquement pour les réservations actives associées aux annonces personnelles.
- Dans « Mes réservations », afficher l'annulation uniquement pour une réservation emprunteur active.
- Pour une réservation terminée, afficher le lien `/items/{item_id}` afin de déposer ou consulter l'avis sur la page qui contient déjà ce parcours.
- Réutiliser les routes frontend d'annulation et de clôture ; accepter un retour à `/mon-espace` uniquement si la valeur est exactement ce chemin. Conserver les redirections existantes pour les formulaires du détail.
- Afficher les notifications de réussite ou de conflit sur l'espace après redirection. Les erreurs d'autorisation ne doivent pas produire une confirmation de succès.

**Tests à écrire :**

- `test_ac_02_2_preteur_voit_cloture_pour_reservation_active`.
- `test_ac_03_2_emprunteur_peut_annuler_une_reservation_active`.
- `test_ac_03_3_reservation_terminee_lie_au_detail_pour_avis`.
- `test_reservation_inactive_ne_propose_aucune_action`.
- `test_action_de_cloture_depuis_mon_espace_revient_sur_la_page`.
- `test_action_ne_peut_pas_rediriger_vers_un_site_externe`.
- Vérifier que les parcours d'avis et les redirections historiques du détail restent inchangés.

**Critères d'acceptation couverts :** AC-02.2, AC-02.3, AC-03.2, AC-03.3, AC-03.4.

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests -p "test_mon_espace_flow.py"
docker compose run --rm frontend python -m unittest discover -s tests -p "test_reviews_flow.py"
```

### Étape 6 — Vérifier l'intégration complète

**Objectif :** valider tous les critères et les contrats sans migration.

**Vérification automatisée :**

```bash
docker compose up -d --build
docker compose run --rm backend pytest
docker compose run --rm frontend python -m unittest discover -s tests
```

**Critères d'acceptation couverts :** AC-01.1 à AC-03.4.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
| --- | --- | --- |
| AC-01.1 | `test_ac_01_1_mon_espace_affiche_les_deux_sections` | 4 |
| AC-01.2 | `test_ac_01_2_visiteur_est_redirige_vers_connexion_sans_donnees` | 4 |
| AC-01.3 | `test_ac_01_3_section_annonces_vide_affiche_message_et_lien_creation` | 4 |
| AC-01.4 | `test_ac_01_4_section_reservations_vide_affiche_message_et_lien_catalogue` | 4 |
| AC-02.1 | `test_ac_02_1_liste_items_mine_retourne_uniquement_les_annonces_du_proprietaire`, `test_ac_02_1_liste_reservations_mine_inclut_les_reservations_des_annonces_du_proprietaire`, `test_ac_02_1_annonces_affichent_reservations_associees_et_statuts` | 1, 2, 4 |
| AC-02.2 | `test_ac_02_2_preteur_voit_cloture_pour_reservation_active` | 5 |
| AC-02.3 | `test_ac_02_3_liste_items_mine_exige_un_utilisateur_authentifie`, `test_ac_02_3_et_03_4_liste_reservations_mine_exclut_les_tiers` | 1, 2, 5 |
| AC-03.1 | `test_ac_03_1_liste_reservations_mine_retourne_celles_de_l_emprunteur`, `test_ac_03_1_reservations_emprunteur_filtrees_par_borrower_id` | 2, 4 |
| AC-03.2 | `test_ac_03_2_emprunteur_peut_annuler_une_reservation_active` | 5 |
| AC-03.3 | `test_ac_03_3_reservation_terminee_lie_au_detail_pour_avis` | 5 |
| AC-03.4 | `test_ac_02_3_et_03_4_liste_reservations_mine_exclut_les_tiers`, `test_reservation_inactive_ne_propose_aucune_action` | 2, 5 |

## 5. Migration et retour arrière

- **Migration :** aucune. `borrower_id` existe déjà sur le modèle de réservation ; son exposition dans `ReservationRead` ne change pas la base.
- **Compatibilité API :** les paramètres personnels sont optionnels et les lectures sans filtre conservent leur comportement. L'ajout d'un champ de réponse ne nécessite pas de modification des consommateurs existants.
- **Retour arrière :** retirer le routeur, le template, le lien de navigation, les appels frontend et les formulaires associés ; annuler les adaptations des filtres, services, repositories et schémas de réponse. Aucune donnée n'est à restaurer.
- **Déploiement :** livrer les contrats backend avec le frontend qui les consomme ; en cas de retour arrière coordonné, retirer la dépendance frontend aux filtres personnels avant de les supprimer côté API.

## 6. Recette manuelle

- Ouvrir `/mon-espace` sans cookie : vérifier la redirection vers `/connexion` et l'absence de données personnelles.
- Se connecter en tant qu'Alice, propriétaire d'une annonce avec des réservations : vérifier l'annonce, les réservations associées et la clôture uniquement pour une réservation active.
- Se connecter en tant que Bob, emprunteur : vérifier ses réservations, leur statut, l'annulation uniquement lorsqu'elle est active et le lien vers le détail après un prêt terminé.
- Vérifier avec un tiers que ses sections n'affichent pas les annonces et réservations des autres utilisateurs et que les actions restent protégées par l'API.
- Vérifier le double rôle : la réservation apparaît dans chacune des sections concernées.
- Utiliser un compte sans annonce et sans réservation empruntée : vérifier les deux messages d'état vide et leurs liens utiles.
- Vérifier que les actions depuis « Mon espace » reviennent sur cette page, que le retour vers une URL externe est impossible et que les actions depuis les pages détail conservent leur comportement.
- Vérifier un historique de plus de 100 résultats : toutes les pages sont chargées, sans omission silencieuse.
