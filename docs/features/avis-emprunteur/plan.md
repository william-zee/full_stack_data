# Plan d'implémentation — Avis emprunteur

**Fiche :** `docs/features/avis-emprunteur/fiche.md` | **Statut :** validé

## 1. Rappel du périmètre

- **User stories couvertes par ce plan :** US-01 (déposer un avis prêteur-vers-emprunteur), US-02 (afficher la réputation de l'emprunteur dans « Mon espace »).
- **Hors plan (renvoyé à une itération suivante) :** modification ou suppression d'un avis, réponse de l'emprunteur, modération, signalement, contestation, profil public, notifications e-mail et évaluations distinctes du matériel ou du comportement.

## 2. Décisions retenues

- Créer une nouvelle table `avis_emprunteur` sans modifier les modèles, schémas, routes ou migrations de la table `avis` existante.
- Lier `avis_emprunteur.reservation_id` à `reservations.id` avec `ON DELETE CASCADE`, une unicité sur `reservation_id`, une note entière entre `1` et `5` et un commentaire nullable.
- Conserver `created_at` comme date/heure timezone-aware avec valeur serveur.
- Déposer un avis uniquement sur une réservation au statut `terminee`.
- Identifier le prêteur exclusivement depuis le jeton JWT et vérifier qu'il possède le matériel de la réservation.
- Autoriser le dépôt sans délai maximal tant que la réservation reste terminée.
- Normaliser un commentaire composé uniquement d'espaces blancs en `None`, comme pour les avis V1.
- Arrondir la moyenne de réputation emprunteur à une décimale.
- Afficher dans « Mon espace » la moyenne, le nombre d'avis et tous les commentaires non nuls reçus par l'emprunteur, du plus récent au plus ancien.
- Charger les moyennes, nombres d'avis et commentaires par lot, sans requête N+1.
- Ne jamais renvoyer ou afficher l'identité, l'identifiant ou toute autre donnée privée des prêteurs auteurs des commentaires.
- Conserver entièrement les comportements existants de l'avis V1 emprunteur-vers-prêteur.
- La migration Alembic sera réversible avec `upgrade` et `downgrade`.

## 3. Étapes

### Étape 1 — Créer la table, le modèle et la migration Alembic

**Objectif :** Ajouter une persistance dédiée aux avis prêteur-vers-emprunteur sans modifier la table `avis` V1.

**Fichiers touchés :**

- `backend/app/models/avis_emprunteur.py`
- `backend/app/models/reservation.py`
- `backend/app/models/__init__.py`
- `backend/alembic/versions/<revision>_create_avis_emprunteur.py`
- `backend/tests/conftest.py`
- `backend/tests/test_avis_emprunteur.py`

**Changements :**

- Créer le modèle SQLAlchemy `AvisEmprunteur` pour la table `avis_emprunteur`.
- Ajouter les colonnes `id`, `reservation_id`, `note`, `commentaire` nullable et `created_at`.
- Définir `fk_avis_emprunteur_reservation_id` vers `reservations.id` avec suppression en cascade.
- Définir `uq_avis_emprunteur_reservation_id` comme contrainte d'unicité sur `reservation_id`.
- Définir `ck_avis_emprunteur_note_range` avec `note >= 1 AND note <= 5`.
- Ajouter la relation SQLAlchemy entre `Reservation` et `AvisEmprunteur`.
- Ajouter les imports du nouveau modèle dans `models/__init__.py` afin que les métadonnées soient enregistrées.
- Créer une migration Alembic dont `upgrade` crée la table et ses contraintes, puis crée les index nécessaires.
- Faire réaliser par `downgrade` les opérations inverses : suppression des index puis suppression de la table.
- Ne modifier ni `Avis`, ni `avis`, ni les relations V1 sur `Reservation`.

**Tests à écrire :**

- `test_ac_01_1_creation_persiste_un_avis_emprunteur_unique` : vérifie la persistance avec un commentaire et le rejet d'un second enregistrement sur la même réservation.
- `test_ac_01_6_contrainte_sql_note_avis_emprunteur_hors_limite` : vérifie le rejet en base pour une note inférieure à `1` ou supérieure à `5`.
- `test_ac_01_1_creation_persiste_commentaire_blanc_comme_null` : vérifie que les commentaires uniquement blancs sont convertis à `None`.
- `test_av1_table_avis_emprunteur_ne_modifie_pas_avis_v1` : vérifie que les données de la table `avis` existante restent séparées.

**Critères d'acceptation couverts :** AC-01.1, AC-01.6

**Vérification :**

```bash
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend pytest tests/test_avis_emprunteur.py -k "test_ac_01_1 or test_ac_01_6 or test_av1"
docker compose run --rm backend alembic downgrade -1
docker compose run --rm backend alembic upgrade head
```

### Étape 2 — Ajouter les schémas, repository et logique métier

**Objectif :** Centraliser les règles d'autorisation, de statut, de doublon, de validation et d'agrégation dans les couches métier.

**Fichiers touchés :**

- `backend/app/schemas/avis_emprunteur.py`
- `backend/app/repositories/avis_emprunteur.py`
- `backend/app/services/avis_emprunteur.py`
- `backend/app/repositories/reservation.py`
- `backend/app/repositories/item.py`
- `backend/tests/test_avis_emprunteur.py`

**Changements :**

- Ajouter `AvisEmprunteurCreate` avec une note `StrictInt` bornée entre `1` et `5` et un commentaire facultatif.
- Réutiliser un validateur de commentaire qui transforme une chaîne composée uniquement d'espaces blancs en `None`.
- Ajouter `AvisEmprunteurRead` avec `id`, `reservation_id`, `note`, `commentaire` et `created_at`.
- Ajouter `CommentaireAvisEmprunteurRead` contenant uniquement `note`, `commentaire` et `created_at`, sans identifiant de réservation ni donnée d'auteur.
- Ajouter un schéma de réputation contenant `moyenne: float | None`, `nombre: int` et la liste `commentaires: list[CommentaireAvisEmprunteurRead]`.
- Implémenter `AvisEmprunteurRepository.create`, `get_by_reservation_id`, l'agrégation par emprunteur et la lecture des commentaires.
- Calculer les moyennes en une seule agrégation SQL, arrondies à une décimale dans le service.
- Trier les commentaires par `created_at` décroissant puis par `id` décroissant pour un ordre déterministe.
- Interroger tous les emprunteurs concernés par lot à partir des réservations chargées pour « Mon espace ».
- Ne récupérer ni identifiant ni identité des auteurs des commentaires ; seul le contenu autorisé est exposé.
- Implémenter `AvisEmprunteurService.create_avis_emprunteur(reservation_id, current_user_id, data)`.
- Refuser une réservation absente, une réservation active ou annulée, un utilisateur autre que le propriétaire du matériel et un avis déjà existant.
- Autoriser toutes les réservations déjà au statut `terminee`, y compris celles terminées avant la mise en production.
- Implémenter une lecture unique regroupant les avis déjà déposés sur chaque réservation terminée et les réputations des emprunteurs concernés par le prêteur authentifié.
- Vérifier qu'une réservation consultée appartient à une annonce du prêteur courant avant d'exposer les données de son emprunteur.
- Ne modifier ni les règles ni les méthodes du service V1 `AvisService`.

**Tests à écrire :**

- `test_ac_01_2_visiteur_depose_avis_emprunteur_refuse` : vérifie qu'un utilisateur anonyme ne peut pas déposer.
- `test_ac_01_3_tiers_depose_avis_emprunteur_refuse` : vérifie qu'un emprunteur, un tiers ou tout non-propriétaire ne peut pas déposer.
- `test_ac_01_4_reservation_absente_active_annulee_refusee` : vérifie les ressources absentes et les états actifs ou annulés.
- `test_ac_01_5_second_avis_emprunteur_meme_reservation_refuse` : vérifie l'unicité métier.
- `test_ac_01_6_note_absente_non_entiere_ou_hors_limite_refusee` : vérifie l'absence de note, les nombres flottants, `0`, `6` et les valeurs hors intervalle.
- `test_ac_02_1_reputation_emprunteur_agregee_sans_n1` : vérifie moyenne arrondie, nombre d'avis et une seule requête d'agrégation par lot.
- `test_ac_02_1_commentaires_emprunteur_triees_plus_recent_au_plus_ancien` : vérifie les commentaires non nuls, leur ordre et l'absence d'identité privée.
- `test_ac_02_2_emprunteur_sans_avis_retourne_absence` : vérifie moyenne nulle et nombre égal à zéro.
- `test_ac_02_3_reputation_emprunteur_reservee_preteur_proprietaire` : vérifie qu'un tiers ou un visiteur ne reçoit aucune donnée.
- `test_ac_02_4_reservation_active_annulee_ne_propose_aucun_depot_avis_emprunteur` : vérifie l'interdiction au niveau métier.
- `test_av1_creation_consultation_avis_preteur_inchanges` : vérifie que les scénarios existants de l'avis emprunteur-vers-prêteur restent identiques.

**Critères d'acceptation couverts :** AC-01.2, AC-01.3, AC-01.4, AC-01.5, AC-01.6, AC-02.1, AC-02.2, AC-02.3, AC-02.4

**Vérification :**

```bash
docker compose run --rm backend pytest tests/test_avis_emprunteur.py
docker compose run --rm backend pytest tests/test_avis.py
docker compose run --rm backend pytest -k "avis_emprunteur or avis"
```

### Étape 3 — Exposer les opérations API dédiées

**Objectif :** Fournir les opérations HTTP minimales nécessaires au dépôt, à la lecture globale de « Mon espace » et à la consultation de l'avis déjà publié.

**Fichiers touchés :**

- `backend/app/routers/avis_emprunteur.py`
- `backend/app/main.py`
- `backend/tests/test_avis_emprunteur.py`

**Changements :**

- Ajouter un routeur FastAPI dédié aux avis emprunteur.
- Exposer `POST /reservations/{reservation_id}/avis-emprunteur` pour déposer un avis.
- Exposer `GET /mon-espace/avis-emprunteurs` pour un chargement unique de « Mon espace », en utilisant uniquement l'identité du prêteur extraite du jeton JWT.
- Ne recevoir aucun `borrower_id` arbitraire, ni aucun identifiant d'emprunteur sélectionné par le client, sur les opérations de lecture.
- Déduire côté backend les emprunteurs à partir des réservations actives ou terminées dont les annonces appartiennent au prêteur authentifié.
- Le chargement unique doit retourner les avis emprunteur déjà déposés, indexés par `reservation_id`, pour que chaque réservation terminée affiche son avis existant sans action de dépôt.
- Chaque entrée doit contenir la réputation agrégée de l'emprunteur concerné : moyenne à une décimale, nombre d'avis et commentaires sécurisés.
- Les commentaires exposés utilisent uniquement `CommentaireAvisEmprunteurRead` avec `note`, `commentaire` et `created_at`.
- Ne pas exposer d'opération publique de profil, de liste globale ou de dossier d'emprunteur.
- Ne pas ajouter de route de modification ou suppression.
- Protéger les deux opérations avec un JWT valide.
- Revenir en `201` après création réussie.
- Revenir en `401` sans authentification, `403` si l'utilisateur n'est pas propriétaire du matériel, `404` si la réservation n'existe pas, `409` si elle est active, annulée ou déjà évaluée par ce prêteur, et `422` si la note est absente, flottante ou hors de `1..5`.
- Pour `GET /mon-espace/avis-emprunteurs`, revenir en `200` avec les données autorisées ou en `401` sans authentification.
- Ne jamais renvoyer les identifiants ou noms privés des prêteurs auteurs des commentaires.
- Enregistrer le routeur dans `app/main.py` sans modifier les routeurs V1 existants.
- Conserver les erreurs métier existantes pour absence, droits, état, doublon et validation.

**Tests à écrire :**

- `test_ac_01_1_preteur_depose_avis_emprunteur_reservation_terminee` : vérifie `201` et la persistance pour le propriétaire sur une réservation terminée.
- `test_ac_01_1_commentaire_blanc_retourne_aucun_commentaire` : vérifie la réponse normalisée.
- `test_ac_01_2_depot_avis_emprunteur_anonyme_refuse` : vérifie `401` sans authentification.
- `test_ac_01_3_depot_avis_emprunteur_par_tiers_refuse` : vérifie `403` pour un tiers ou tout non-propriétaire.
- `test_ac_01_4_depot_avis_emprunteur_reservation_non_terminee_refuse` : vérifie `409` sur une réservation active ou annulée.
- `test_ac_01_4_depot_avis_emprunteur_reservation_inexistante_refuse` : vérifie `404` sur une réservation absente.
- `test_ac_01_5_depot_second_avis_emprunteur_refuse` : vérifie `409` lors d'un doublon.
- `test_ac_01_5_chargement_mon_espace_retourne_avis_deja_depose` : vérifie que chaque réservation terminée reprend son avis existant et ne propose pas de nouveau dépôt.
- `test_ac_01_6_payload_avis_emprunteur_invalide_refuse` : vérifie `422` pour les notes absentes, flottantes ou hors limites.
- `test_ac_02_1_lecture_reputation_emprunteur_retourne_moyenne_nombre_commentaires` : vérifie `200`, le contrat et l'absence de données privées.
- `test_ac_02_1_chargement_mon_espace_est_unique` : vérifie qu'une seule requête dérive les données du prêteur authentifié sans paramètre arbitraire.
- `test_ac_02_3_lecture_reputation_emprunteur_tiers_refusee` : vérifie que seules les données des réservations propres au prêteur sont exposées.
- `test_av1_routes_avis_emprunteur_vers_preteur_inchangees` : vérifie que les routes V1 continuent de fonctionner sur leur cheminement existant.

**Critères d'acceptation couverts :** AC-01.1, AC-01.2, AC-01.3, AC-01.4, AC-01.5, AC-01.6, AC-02.1, AC-02.3

**Vérification :**

```bash
docker compose run --rm backend pytest tests/test_avis_emprunteur.py
docker compose run --rm backend pytest tests/test_avis.py
docker compose run --rm backend pytest -k "avis_emprunteur or avis"
```

### Étape 4 — Compléter le client API et « Mon espace »

**Objectif :** Permettre au prêteur de déposer un avis emprunteur et de consulter les informations disponibles dans sa page personnelle.

**Fichiers touchés :**

- `frontend/app/api_client.py`
- `frontend/app/routers/mon_espace.py`
- `frontend/app/routers/reservations.py`
- `frontend/app/templates/mon_espace.html`
- `frontend/tests/test_api_client.py`
- `frontend/tests/test_mon_espace_flow.py`
- `frontend/tests/test_reviews_flow.py`

**Changements :**

- Étendre `ApiClient` avec les appels dédiés `POST /reservations/{reservation_id}/avis-emprunteur` et `GET /mon-espace/avis-emprunteurs`.
- Pour le formulaire HTML, convertir la valeur textuelle de la note en `int` avant l'appel API afin que Pydantic `StrictInt` reçoive un entier.
- Conserver une valeur absente ou non convertible comme donnée invalide pour afficher l'erreur de validation au lieu d'une conversion trompeuse.
- Effectuer un seul appel API de données empreinteur depuis `mon_espace.py`, dérivé du token du prêteur connecté.
- Ne transmettre aucun `borrower_id` arbitraire depuis le frontend.
- Associer en mémoire les données chargées aux réservations propres du prêteur.
- Ajouter dans « Mes annonces » l'action de dépôt uniquement pour une réservation terminée sans avis existant.
- Afficher l'avis déjà publié sur chaque réservation terminée sans bouton de modification ou suppression.
- Ne proposer aucune action sur une réservation active ou annulée.
- Afficher la moyenne à une décimale, le nombre d'avis ou l'indication « Aucun avis ».
- Afficher tous les commentaires disponibles du plus récent au plus ancien, sans pagination.
- Ne pas afficher l'identité ou les données privées des autres prêteurs.
- Afficher les commentaires uniquement pour les emprunteurs liés aux réservations des annonces du prêteur connecté.
- Conserver inchangés les formulaires et liens V1 de l'avis emprunteur-vers-prêteur.

**Tests à écrire :**

- `test_ac_01_1_mon_espace_preteur_depose_avis_emprunteur` : vérifie l'envoi du formulaire et son succès.
- `test_ac_01_1_mon_espace_commentaire_blanc_normalise` : vérifie qu'un commentaire blanc est envoyé comme absent.
- `test_ac_01_2_mon_espace_visiteur_action_avis_emprunteur_absente` : vérifie qu'un visiteur est redirigé ou ne voit pas l'action.
- `test_ac_01_3_mon_espace_tiers_action_avis_emprunteur_absente` : vérifie que l'action n'apparaît pas pour un tiers.
- `test_ac_01_4_mon_espace_reservation_active_annulee_sans_action` : vérifie l'absence d'action hors réservations terminées.
- `test_ac_01_5_mon_espace_second_avis_emprunteur_refuse` : vérifie l'affichage sans action de dépôt après un avis existant.
- `test_ac_01_5_mon_espace_affiche_avis_emprunteur_deja_depose` : vérifie que l'avis publié est lu sur chaque réservation terminée.
- `test_ac_01_6_mon_espace_note_invalide_affiche_erreur` : vérifie l'absence ou l'invalidité de la note.
- `test_ac_02_1_mon_espace_affiche_reputation_commentaires_non_prives` : vérifie moyenne, nombre, commentaires triés et absence d'identité privée.
- `test_ac_02_1_mon_espace_charge_les_avis_en_un_seul_appel` : vérifie qu'une seule lecture est effectuée côté API.
- `test_ac_02_2_mon_espace_affiche_absence_reputation_emprunteur` : vérifie l'indication explicite sans moyenne trompeuse.
- `test_ac_02_3_mon_espace_ne_leak_aucune_reputation_tiers` : vérifie qu'un utilisateur non propriétaire ne reçoit aucune donnée.
- `test_ac_02_4_mon_espace_reservation_active_annulee_sans_depot` : vérifie l'absence d'action sur les états non terminés.
- `test_av1_reviews_flow_conserve_formulaire_emprunteur_vers_preteur` : vérifie qu'un avis V1 reste affiché, enregistré et consultable comme avant.

**Critères d'acceptation couverts :** AC-01.1, AC-01.2, AC-01.3, AC-01.4, AC-01.5, AC-01.6, AC-02.1, AC-02.2, AC-02.3, AC-02.4

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests -p "test_api_client.py"
docker compose run --rm frontend python -m unittest discover -s tests -p "test_mon_espace_flow.py"
docker compose run --rm frontend python -m unittest discover -s tests -p "test_reviews_flow.py"
docker compose run --rm frontend python -m unittest discover -s tests
```

### Étape 5 — Exécuter les régressions complètes et la recette

**Objectif :** Confirmer que la V2 n'altère pas les 86 tests backend existants, les 34 tests frontend existants, ni le parcours V1 des avis.

**Fichiers touchés :**

- Aucun fichier d'implémentation obligatoire à cette étape.
- Modifications éventuelles limitées aux tests détectant une régression réellement liée à la feature.

**Changements :**

- Exécuter les migrations avant la suite backend.
- Exécuter toute la suite backend existante augmentée des nouveaux tests.
- Exécuter toute la suite frontend existante augmentée des nouveaux tests.
- Exécuter spécifiquement les suites V1 des avis et de « Mon espace ».
- Vérifier les réservations déjà terminées avant le déploiement.
- Vérifier qu'une réservation ne peut produire qu'un avis emprunteur.
- Vérifier qu'un commentaire blanc apparaît comme absent.
- Vérifier la moyenne arrondie à une décimale.
- Vérifier qu'aucune donnée privée de prêteur n'est renvoyée avec les commentaires.

**Tests à écrire :**

- Aucun nouveau test d'implémentation requis à cette étape ; les tests prévus aux étapes précédentes doivent être verts.
- Conserver les suites complètes actuelles comme gardes de régression.

**Critères d'acceptation couverts :** Tous les critères AC-01.1 à AC-02.4.

**Vérification :**

```bash
docker compose up -d --build
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend pytest
docker compose run --rm frontend python -m unittest discover -s tests
```

Résultat attendu :

- `86 + nouveaux` tests backend passent.
- `34 + nouveaux` tests frontend passent.
- Les scénarios V1 emprunteur-vers-prêteur restent inchangés.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
| --- | --- | --- |
| AC-01.1 | `test_ac_01_1_creation_persiste_un_avis_emprunteur_unique` ; `test_ac_01_1_preteur_depose_avis_emprunteur_reservation_terminee` ; `test_ac_01_1_mon_espace_preteur_depose_avis_emprunteur` ; `test_ac_01_1_commentaire_blanc_retourne_aucun_commentaire` ; `test_ac_01_1_mon_espace_commentaire_blanc_normalise` | 1, 3, 4 |
| AC-01.2 | `test_ac_01_2_visiteur_depose_avis_emprunteur_refuse` ; `test_ac_01_2_depot_avis_emprunteur_anonyme_refuse` ; `test_ac_01_2_mon_espace_visiteur_action_avis_emprunteur_absente` | 2, 3, 4 |
| AC-01.3 | `test_ac_01_3_tiers_depose_avis_emprunteur_refuse` ; `test_ac_01_3_depot_avis_emprunteur_par_tiers_refuse` ; `test_ac_01_3_mon_espace_tiers_action_avis_emprunteur_absente` | 2, 3, 4 |
| AC-01.4 | `test_ac_01_4_reservation_absente_active_annulee_refusee` ; `test_ac_01_4_depot_avis_emprunteur_reservation_non_terminee_refuse` ; `test_ac_01_4_depot_avis_emprunteur_reservation_inexistante_refuse` ; `test_ac_01_4_mon_espace_reservation_active_annulee_sans_action` | 2, 3, 4 |
| AC-01.5 | `test_ac_01_5_second_avis_emprunteur_meme_reservation_refuse` ; `test_ac_01_5_depot_second_avis_emprunteur_refuse` ; `test_ac_01_5_chargement_mon_espace_retourne_avis_deja_depose` ; `test_ac_01_5_mon_espace_second_avis_emprunteur_refuse` ; `test_ac_01_5_mon_espace_affiche_avis_emprunteur_deja_depose` | 2, 3, 4 |
| AC-01.6 | `test_ac_01_6_contrainte_sql_note_avis_emprunteur_hors_limite` ; `test_ac_01_6_note_absente_non_entiere_ou_hors_limite_refusee` ; `test_ac_01_6_payload_avis_emprunteur_invalide_refuse` ; `test_ac_01_6_mon_espace_note_invalide_affiche_erreur` | 1, 2, 3, 4 |
| AC-02.1 | `test_ac_02_1_reputation_emprunteur_agregee_sans_n1` ; `test_ac_02_1_commentaires_emprunteur_triees_plus_recent_au_plus_ancien` ; `test_ac_02_1_lecture_reputation_emprunteur_retourne_moyenne_nombre_commentaires` ; `test_ac_02_1_chargement_mon_espace_est_unique` ; `test_ac_02_1_mon_espace_affiche_reputation_commentaires_non_prives` ; `test_ac_02_1_mon_espace_charge_les_avis_en_un_seul_appel` | 2, 3, 4 |
| AC-02.2 | `test_ac_02_2_emprunteur_sans_avis_retourne_absence` ; `test_ac_02_2_mon_espace_affiche_absence_reputation_emprunteur` | 2, 4 |
| AC-02.3 | `test_ac_02_3_reputation_emprunteur_reservee_preteur_proprietaire` ; `test_ac_02_3_lecture_reputation_emprunteur_tiers_refusee` ; `test_ac_02_3_mon_espace_ne_leak_aucune_reputation_tiers` | 2, 3, 4 |
| AC-02.4 | `test_ac_02_4_reservation_active_annulee_ne_propose_aucun_depot_avis_emprunteur` ; `test_ac_02_4_mon_espace_reservation_active_annulee_sans_depot` | 2, 4 |

## 5. Migration et retour arrière

- **Réversibilité :** La migration doit fournir `upgrade` et `downgrade`. `upgrade` crée uniquement `avis_emprunteur` avec ses index et contraintes ; `downgrade` supprime les index puis la table.
- **Données existantes :** Les données de `avis` restent strictement inchangées. Les réservations déjà terminées restent éligibles au dépôt immédiat d'un avis emprunteur.
- **Suppression en cascade :** La suppression d'une réservation supprime les avis emprunteur associés ; supprimer l'annonce supprime les réservations et leurs avis grâce aux relations existantes.
- **Retour arrière après livraison :** Désactiver les opérations et écrans de la V2, exécuter `docker compose run --rm backend alembic downgrade -1`, puis retirer les composants backend/frontend déployés en conservant la table `avis` V1.
- **Données à supprimer :** Seuls les avis enregistrés dans `avis_emprunteur` sont supprimés par le downgrade ; aucune donnée de `avis` n'est touchée.
- **Déploiement coordonné :** Livrer la migration et les composants backend avant d'activer les formulaires frontend afin d'éviter des appels vers une opération inexistante.

## 6. Recette manuelle

- Se connecter en tant que propriétaire d'une annonce avec une réservation terminée.
- Vérifier que l'action de dépôt d'avis emprunteur apparaît uniquement sur cette réservation terminée.
- Soumettre une note entière de `1` à `5` avec un commentaire optionnel.
- Soumettre un commentaire composé uniquement d'espaces blancs et vérifier qu'il est enregistré comme absent.
- Recharger « Mon espace » et vérifier que l'avis publié est affiché sans action de modification ou suppression.
- Tenter de soumettre un second avis pour la même réservation et vérifier son refus.
- Tenter le dépôt en étant anonyme, emprunteur de la réservation sans être propriétaire, tiers ou propriétaire d'une autre annonce ; vérifier `401`, `403`, `404`, `409` ou `422` selon le cas.
- Ouvrir une réservation active ou annulée et vérifier qu'aucune action de dépôt n'est proposée.
- Ouvrir une annonce personnelle pour un emprunteur déjà évalué et vérifier la moyenne arrondie à une décimale, le nombre d'avis et tous les commentaires présents du plus récent au plus ancien.
- Vérifier qu'aucune identité ni donnée privée des prêteurs auteurs n'est affichée.
- Ouvrir un emprunteur sans avis et vérifier l'indication explicite d'absence, sans moyenne fictive.
- Vérifier qu'une réservation déjà terminée avant la mise en production permet immédiatement le dépôt.
- Vérifier qu'un seul chargement de « Mon espace » fournit les avis par réservation et les réputations des emprunteurs concernés.
- Jouer les parcours existants de l'avis emprunteur-vers-prêteur sur une réservation terminée et vérifier qu'ils restent identiques.
- Exécuter les tests backend et frontend complets, puis vérifier que tous les tests existants et nouveaux restent verts.
