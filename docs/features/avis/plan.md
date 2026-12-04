# Plan d'implémentation — Avis sur les prêts terminés

**Fiche :** `docs/features/avis/fiche.md` | **Statut :** validé

## 1. Rappel du périmètre

- **User stories couvertes par ce plan :** US-01 (clôturer un prêt), US-02 (déposer un avis), US-03 (consulter la réputation sur une annonce).
- **Hors plan (renvoyé à une itération suivante) :** modification ou suppression d'un avis, notation de l'emprunteur par le prêteur, modération/signalement/contestation, droit de réponse du prêteur, évaluations séparées matériel vs prêteur.

## 2. Décisions retenues

- **Clôture d'un prêt :** `PATCH /reservations/{reservation_id}/cloturer` (authentifié, réservé au propriétaire du matériel sur une réservation `active`).
- **Dépôt d'un avis :** `POST /reservations/{reservation_id}/avis` (authentifié, réservé à l'emprunteur sur une réservation `terminee`, 1 seul avis non modifiable).
- **Consultation de la réputation :** `GET /items/{item_id}/reputation` (public, calcul à la lecture par agrégation SQL).
- **Validation & présentation :** note entière stricte entre `1` et `5`, commentaire optionnel stocké en base mais non affiché sur l'annonce dans le MVP, moyenne arrondie à 1 décimale avec le nombre d'avis.
- **Cycle de vie :** suppression en cascade des avis si la réservation associée est supprimée ; toutes les autorisations vérifiées dans `services/` à partir de l'identité extraite du JWT.

## 3. Étapes

### Étape 1 — Implémenter le prérequis : clôture du prêt par le propriétaire

**Objectif :** Permettre au propriétaire du matériel de passer une réservation `active` à `terminee`.

**Fichiers touchés :**
- `backend/schemas/reservation.py`
- `backend/services/reservation.py`
- `backend/routers/reservations.py`
- `tests/test_reservations.py`
- `tests/test_permissions.py`

**Changements :**
- Étendre `ReservationRead.statut` à `Literal["active", "annulee", "terminee"]`.
- Ajouter `ReservationService.close_reservation(reservation_id, current_user_id)` : refuser avec `404` si la réservation n'existe pas, `403` si `current_user_id` n'est pas le propriétaire de l'annonce (`item.owner_id`), `409` si la réservation est `annulee` ou déjà `terminee`, puis passer le statut à `terminee`.
- Ajouter la route authentifiée `PATCH /reservations/{reservation_id}/cloturer` renvoyant `200` avec la réservation mise à jour.

**Tests à écrire :**
- `test_ac_01_1_proprietaire_cloture_reservation_active` : vérifie `200` et le passage du statut à `terminee`.
- `test_ac_01_2_cloture_reservation_inexistante_inactive_terminee_refusee` : vérifie `404` sur réservation inexistante et `409` sur réservation `annulee` ou `terminee`.
- `test_ac_01_2_cloture_reservation_par_anonyme_emprunteur_ou_tiers_refusee` : vérifie `401` sans jeton et `403` pour l'emprunteur ou un tiers.
- `test_ac_01_2_cloture_deja_effectuee_ne_change_pas_reservation` : vérifie qu'une seconde clôture est refusée (`409`) sans altérer l'état.

**Critères d'acceptation couverts :** AC-01.1, AC-01.2

**Vérification :**
```bash
docker compose run --rm backend pytest -k "test_ac_01_"
```

---

### Étape 2 — Ajouter le modèle `Avis` et sa migration Alembic

**Objectif :** Fournir une table `avis` avec contraintes nommées d'unicité par réservation et de bornes sur la note.

**Fichiers touchés :**
- `backend/models/avis.py`
- `backend/models/__init__.py`
- `backend/models/reservation.py`
- `backend/alembic/versions/<revision>_create_avis.py`
- `tests/conftest.py`

**Changements :**
- Créer le modèle `Avis` (`id`, `reservation_id`, `note`, `commentaire` nullable, `created_at`).
- Définir les contraintes nommées : clé étrangère `fk_avis_reservation_id` vers `reservations.id` (`ON DELETE CASCADE`), contrainte d'unicité `uq_avis_reservation_id` sur `reservation_id`, contrainte `ck_avis_note_range` (`note >= 1 AND note <= 5`).
- Ajouter la relation SQLAlchemy entre `Reservation` et `Avis`.
- Générer la migration Alembic réversible (`upgrade` et `downgrade`) avec index sur `reservation_id`.

**Tests à écrire :**
- `test_ac_02_1_creation_persiste_un_avis_unique` : vérifie la persistance en base et le rejet d'un doublon par `uq_avis_reservation_id`.
- `test_ac_02_4_contrainte_sql_note_hors_limite_refusee` : vérifie le rejet au niveau base (`ck_avis_note_range`) pour une note `< 1` ou `> 5`.

**Critères d'acceptation couverts :** AC-02.1, AC-02.4

**Vérification :**
```bash
docker compose run --rm backend alembic upgrade head && docker compose run --rm backend pytest -k "test_ac_02_1_creation_persiste_un_avis_unique or test_ac_02_4_contrainte_sql"
```

---

### Étape 3 — Implémenter le dépôt d'avis (repository, service, API)

**Objectif :** Permettre à l'emprunteur d'une réservation terminée de publier un unique avis non modifiable.

**Fichiers touchés :**
- `backend/schemas/avis.py`
- `backend/repositories/avis.py`
- `backend/services/avis.py`
- `backend/routers/avis.py`
- `backend/main.py`
- `tests/test_avis.py`

**Changements :**
- Créer les schémas Pydantic `AvisCreate` (`note: StrictInt` contraint entre `1` et `5`, `commentaire: str | None = None` nettoyé en `None` si chaîne blanche) et `AvisRead`.
- Implémenter `AvisRepository` (`create`, `get_by_reservation_id`).
- Implémenter `AvisService.create_avis(reservation_id, current_user_id, data)` : vérifier réservation existante (`404`), statut `terminee` (`409`), `reservation.borrower_id == current_user_id` (`403`), absence d'avis existant (`409`).
- Exposer uniquement `POST /reservations/{reservation_id}/avis` (`201`), sans aucune route `PUT`, `PATCH` ou `DELETE`.

**Tests à écrire :**
- `test_ac_02_1_emprunteur_depose_avis_apres_cloture` : vérifie `201` et la persistance avec ou sans commentaire.
- `test_ac_02_1_avis_ne_peut_pas_etre_modifie_ou_supprime` : vérifie l'absence de routes de modification/suppression (`404`/`405`).
- `test_ac_02_2_avis_sur_reservation_inexistante_refuse` : vérifie `404`.
- `test_ac_02_2_avis_sur_reservation_non_terminee_annulee_refuse` : vérifie `409` sur prêt `active` ou `annulee`.
- `test_ac_02_2_second_avis_refuse` : vérifie `409` lors d'une seconde soumission sur la même réservation.
- `test_ac_02_3_avis_anonyme_refuse` : vérifie `401` sans authentification.
- `test_ac_02_3_avis_par_proprietaire_ou_tiers_refuse` : vérifie `403` si l'acteur n'est pas l'emprunteur.
- `test_ac_02_4_note_absente_non_entiere_ou_hors_intervalle_refusee` : vérifie `422` pour note manquante, flottante (`3.5`), `0` ou `6`.

**Critères d'acceptation couverts :** AC-02.1, AC-02.2, AC-02.3, AC-02.4

**Vérification :**
```bash
docker compose run --rm backend pytest -k "test_ac_02_"
```

---

### Étape 4 — Exposer la réputation publique d'un prêteur sur ses annonces

**Objectif :** Calculer par agrégation SQL et exposer publiquement la note moyenne arrondie à une décimale et le nombre d'avis.

**Fichiers touchés :**
- `backend/schemas/avis.py`
- `backend/repositories/avis.py`
- `backend/services/avis.py`
- `backend/routers/items.py`
- `tests/test_reputation.py`

**Changements :**
- Ajouter le schéma `ReputationRead(moyenne: float | None, nombre: int)`.
- Ajouter une requête d'agrégation (`AVG(avis.note)`, `COUNT(avis.id)`) joignant `Avis -> Reservation -> Item` filtrée sur `owner_id`.
- Dans `AvisService.get_item_reputation(item_id)` : vérifier que l'annonce existe (`404` sinon), retourner `moyenne=None, nombre=0` si aucun avis, sinon `moyenne=round(avg, 1)` et `nombre=count`.
- Exposer `GET /items/{item_id}/reputation` publiquement (sans dépendance JWT).

**Tests à écrire :**
- `test_ac_03_1_reputation_publique_avec_plusieurs_avis` : vérifie le calcul de la moyenne arrondie à 1 décimale et le total d'avis.
- `test_ac_03_1_reputation_disponible_aux_visiteurs_et_utilisateurs` : vérifie le statut `200` en anonyme comme authentifié.
- `test_ac_03_2_preteur_sans_avis_retourne_aucune_moyenne` : vérifie `moyenne: null` et `nombre: 0`.
- `test_ac_03_3_annonce_inexistante_retourne_404` : vérifie `404` sur une annonce inexistante.

**Critères d'acceptation couverts :** AC-03.1, AC-03.2, AC-03.3

**Vérification :**
```bash
docker compose run --rm backend pytest -k "test_ac_03_"
```

---

### Étape 5 — Ajouter les actions et l'affichage dans le frontend

**Objectif :** Permettre la clôture d'un prêt, le dépôt d'avis et la lecture de la réputation depuis la page détail d'une annonce.

**Fichiers touchés :**
- `frontend/api_client.py`
- `frontend/routers/reservations.py`
- `frontend/routers/items.py`
- `frontend/templates/items/detail.html`
- `frontend/static/style.css`

**Changements :**
- Ajouter dans `ApiClient` les méthodes d'appel vers `PATCH /reservations/{id}/cloturer`, `POST /reservations/{id}/avis` et `GET /items/{id}/reputation`.
- Ajouter les routes POST côté frontend pour soumettre la clôture et le formulaire d'avis, et transmettre les erreurs API (`401`, `403`, `409`, `422`, `404`) en messages utilisateur.
- Mettre à jour `detail.html` : afficher la note moyenne (`X.X / 5`) et le nombre d'avis (ou « Aucune réputation établie » si `moyenne` est nulle), afficher le bouton « Clôturer » au propriétaire sur les réservations actives, et afficher le formulaire d'avis à l'emprunteur sur les réservations terminées sans avis (puis l'avis figé sans bouton d'édition/suppression).

**Tests à écrire :**
- Vérification via la suite de tests existante et exécution des scénarios de recette manuelle ci-dessous.

**Critères d'acceptation couverts :** AC-01.1, AC-01.2, AC-02.1, AC-02.2, AC-02.3, AC-02.4, AC-03.1, AC-03.2, AC-03.3

**Vérification :**
```bash
docker compose up -d --build && docker compose run --rm backend pytest
```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
| --- | --- | --- |
| AC-01.1 | `test_ac_01_1_proprietaire_cloture_reservation_active` | 1 |
| AC-01.2 | `test_ac_01_2_cloture_reservation_inexistante_inactive_terminee_refusee` ; `test_ac_01_2_cloture_reservation_par_anonyme_emprunteur_ou_tiers_refusee` ; `test_ac_01_2_cloture_deja_effectuee_ne_change_pas_reservation` | 1 |
| AC-02.1 | `test_ac_02_1_creation_persiste_un_avis_unique` ; `test_ac_02_1_emprunteur_depose_avis_apres_cloture` ; `test_ac_02_1_avis_ne_peut_pas_etre_modifie_ou_supprime` | 2, 3 |
| AC-02.2 | `test_ac_02_2_avis_sur_reservation_inexistante_refuse` ; `test_ac_02_2_avis_sur_reservation_non_terminee_annulee_refuse` ; `test_ac_02_2_second_avis_refuse` | 3 |
| AC-02.3 | `test_ac_02_3_avis_anonyme_refuse` ; `test_ac_02_3_avis_par_proprietaire_ou_tiers_refuse` | 3 |
| AC-02.4 | `test_ac_02_4_contrainte_sql_note_hors_limite_refusee` ; `test_ac_02_4_note_absente_non_entiere_ou_hors_intervalle_refusee` | 2, 3 |
| AC-03.1 | `test_ac_03_1_reputation_publique_avec_plusieurs_avis` ; `test_ac_03_1_reputation_disponible_aux_visiteurs_et_utilisateurs` | 4 |
| AC-03.2 | `test_ac_03_2_preteur_sans_avis_retourne_aucune_moyenne` | 4 |
| AC-03.3 | `test_ac_03_3_annonce_inexistante_retourne_404` | 4 |

## 5. Migration et retour arrière

- **Réversibilité :** La migration est réversible via `docker compose run --rm backend alembic downgrade -1`, qui supprime l'index et la table `avis` sans toucher aux tables `reservations`, `items` ni `users`.
- **Données existantes :** Les réservations existantes conservent leur état actuel ; aucune réservation historique n'est basculée automatiquement vers `terminee`. Un `downgrade` supprime définitivement les avis enregistrés depuis le déploiement.
- **Annulation post-livraison :** Revenir au commit précédent (`git revert`) et exécuter `alembic downgrade -1` avant de redémarrer les conteneurs.

## 6. Recette manuelle

1. En tant que visiteur anonyme, ouvrir une annonce dont le prêteur n'a aucun avis : vérifier l'affichage « Aucune réputation établie » sans moyenne chiffrée.
2. En tant que propriétaire du matériel, ouvrir l'annonce avec une réservation active et cliquer sur « Clôturer » : vérifier que le statut passe à `terminee`.
3. Tenter de clôturer à nouveau la même réservation ou de clôturer en tant qu'emprunteur : vérifier le refus.
4. En tant qu'emprunteur de cette réservation terminée, soumettre une note entre `1` et `5` avec un commentaire : vérifier l'enregistrement et l'absence de bouton de modification ou suppression après rechargement.
5. Tenter de soumettre un second avis sur la même réservation : vérifier le message d'erreur.
6. En tant que visiteur anonyme, recharger l'annonce : vérifier l'affichage de la moyenne arrondie à 1 décimale et du nombre total d'avis.