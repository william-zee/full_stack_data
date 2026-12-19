# Prompts utilisés — avis-emprunteur

- **Branche :** `feature/avis-emprunteur` (créée depuis `main` à `eeca33c`)
- **Outil :** GitHub Copilot (modes Ask / Plan / Agent selon l'étape)
- **Workflow :** Session 6 (`fiche.md` → `plan.md` → implémentation étape par étape avec commits isolés → `review.md` → `prompts.md`)
- **Remarque :** `prompts.md` n'ayant pas été ajouté dans le commit `2ad6e50`, il est consolidé en fin de parcours dans le commit de documentation final. La modification préexistante sur `RETROSPECTIVE.md` (ligne 121) a été maintenue hors de tous les commits.
- **Statut des traces :** prompts exacts conservés pour les étapes 2, 3 et 4 (et prompt de l'étape 5) ; prompts de cadrage et d'étape 1 explicitement **non conservés** (non reconstitués) ; diagnostic `31c6bba` réalisé manuellement.

---

## Cadrage (`fiche.md` et `plan.md`) — `2ad6e50`

- **Commit :** `2ad6e50` — `docs(avis-emprunteur): ajouter fiche, plan et prompts`
- **Fichiers produits :** `docs/features/avis-emprunteur/fiche.md` (132 lignes), `docs/features/avis-emprunteur/plan.md` (326 lignes)
- **Prompt(s) envoyé(s) :**
> Prompt exact non conservé lors de la session initiale (non reconstitué a posteriori).

---

## Étape 1 — Modèle `AvisEmprunteur` et migration Alembic — `370d453`

- **Commit :** `370d453` — `feat(avis-emprunteur): modele AvisEmprunteur et migration alembic`
- **Fichiers modifiés/créés :**
  - `backend/app/models/avis_emprunteur.py` (nouveau)
  - `backend/app/models/reservation.py` (+7 lignes)
  - `backend/app/models/__init__.py` (+2/-1)
  - `backend/alembic/versions/a41c7d9e2b63_create_avis_emprunteur.py` (nouveau)
  - `backend/tests/conftest.py` (+1 import `AvisEmprunteur`)
  - `backend/tests/test_avis_emprunteur.py` (nouveau)
- **Prompt envoyé (mode `Agent`) :**
  > Prompt exact non conservé lors de la session initiale (non reconstitué a posteriori).
- **Vérification post-étape :**
  - `alembic downgrade -1` (`a41c7d9e2b63 -> 63b548f6afaa`) puis `alembic upgrade head` (`a41c7d9e2b63 (head)`).
  - `pytest -rs tests/test_avis_emprunteur.py` : **4 passed, 1 skipped, 3 warnings** (le `skipped` ligne 74 concernait la normalisation du commentaire blanc, différée à l'Étape 2).
  - Table `avis` V1 non modifiée.

---

## Étape 2 — Schémas, repository, service et tests métier — `66299ee`

- **Commit :** `66299ee` — `feat(avis-emprunteur): schemas, repository, service et tests metier`
- **Fichiers modifiés/créés :**
  - `backend/app/schemas/avis_emprunteur.py` (nouveau)
  - `backend/app/repositories/avis_emprunteur.py` (nouveau)
  - `backend/app/services/avis_emprunteur.py` (nouveau)
  - `backend/app/repositories/reservation.py` (+16 lignes)
  - `backend/tests/test_avis_emprunteur.py` (+352 lignes)
- **Prompt envoyé (mode `Agent`) :**
  > Implémente **uniquement l'Étape 2** de `docs/features/avis-emprunteur/plan.md` : schémas, repository, service métier et tests associés dans `backend/tests/test_avis_emprunteur.py`.
  >
  > Contraintes :
  > - Crée `backend/app/schemas/avis_emprunteur.py`, `backend/app/repositories/avis_emprunteur.py` et `backend/app/services/avis_emprunteur.py` (et complète `repositories/reservation.py` ou `repositories/item.py` uniquement si nécessaire).
  > - `AvisEmprunteurCreate` : `note: StrictInt` bornée entre `1` et `5`, `commentaire` facultatif normalisé (`strip()`, chaîne vide → `None`, réutilise la logique de `schemas/avis.py` si possible).
  > - `AvisEmprunteurRead` : `id`, `reservation_id`, `note`, `commentaire`, `created_at`.
  > - `CommentaireAvisEmprunteurRead` : uniquement `note`, `commentaire`, `created_at` (aucun `reservation_id`, ni id/nom/e-mail de prêteur).
  > - Schéma de réputation : `moyenne: float | None` (arrondie à 1 décimale dans le service), `nombre: int`, `commentaires: list[CommentaireAvisEmprunteurRead]` triés par `created_at DESC, id DESC`.
  > - Chargement sans N+1 : agrégation SQL et commentaires chargés par lot pour les emprunteurs liés aux réservations actives ou terminées des annonces du prêteur courant, plus les avis déjà déposés sur ses réservations terminées (`avis_par_reservation` et `reputations_par_emprunteur`).
  > - Exceptions/erreurs métier cohérentes avec `AvisService` existant pour permettre les codes `401`, `403`, `404`, `409`, `422` à l'Étape 3 (sans modifier `AvisService` ni `avis` V1).
  > - Écris tous les tests `test_ac_*` listés à l'Étape 2 ainsi que `test_av1_creation_consultation_avis_preteur_inchanges`. Ne touche pas encore aux routers, à `app/main.py` ni au frontend.
  > - Lance `pytest tests/test_avis_emprunteur.py tests/test_avis.py` et affiche le résultat.
- **Complément demandé à l'exécution :** débloquer le test `skipped` ligne 74 de `tests/test_avis_emprunteur.py` en passant par le schéma/service pour qu'il ne reste plus aucun `skipped`.
- **Vérification post-étape :**
  - `pytest -rs tests/test_avis_emprunteur.py tests/test_avis.py` : **40 passed, 0 skipped, 3 warnings** en 10,05 s (`23` dans `test_avis_emprunteur.py` + `17` dans `test_avis.py`).

---

## Étape 3 — Routes API protégées par JWT et tests HTTP — `f8ddddb`

- **Commit :** `f8ddddb` — `feat(avis-emprunteur): routes API protegees par JWT et tests HTTP`
- **Fichiers modifiés/créés :**
  - `backend/app/routers/avis_emprunteur.py` (nouveau)
  - `backend/app/main.py` (+2/-1)
  - `backend/app/schemas/avis_emprunteur.py` (+5 lignes — schéma de réponse global)
  - `backend/tests/test_avis_emprunteur.py` (+295 lignes)
- **Prompt envoyé (mode `Agent`) :**
  > Implémente **uniquement l'Étape 3** de `docs/features/avis-emprunteur/plan.md` : le routeur FastAPI dédié aux avis emprunteur, son enregistrement dans `backend/app/main.py` et les tests HTTP associés dans `backend/tests/test_avis_emprunteur.py`.
  >
  > Contraintes :
  > - Crée `backend/app/routers/avis_emprunteur.py` et enregistre-le dans `backend/app/main.py` en suivant exactement les conventions de préfixe, de dépendances DB et d'authentification des routers existants (sans modifier les routers V1).
  > - Expose :
  >   - `POST /reservations/{reservation_id}/avis-emprunteur` (`201` en succès ; `401` sans JWT valide ; `403` si l'utilisateur n'est pas propriétaire du matériel ; `404` si réservation inexistante ; `409` si active, annulée ou doublon ; `422` si note absente, flottante ou hors `1..5`).
  >   - `GET /mon-espace/avis-emprunteurs` (`200` en succès ; `401` sans JWT valide), en déduisant le prêteur exclusivement du jeton JWT (aucun `borrower_id` arbitraire en paramètre). Retourne les avis emprunteur déjà déposés par `reservation_id` (réservations terminées) et les réputations agrégées par `borrower_id` (emprunteurs des réservations actives ou terminées du prêteur), avec uniquement `note`, `commentaire` et `created_at` dans les commentaires (zéro identifiant ou donnée privée d'autres prêteurs). Un utilisateur sans annonce ni réservation reçue reçoit deux dictionnaires vides.
  > - Réutilise directement les schémas et le service créés à l'Étape 2 sans les casser ni changer leurs noms si le contrat existe déjà (utilise `avis_par_reservation` et `reputations_par_emprunteur` si le schéma de réponse global reste à créer).
  > - N'ajoute aucune route de profil public, de modification ni de suppression. Ne touche ni au frontend ni à `avis` V1.
  > - Ajoute tous les tests HTTP `test_ac_*` listés à l'Étape 3 du plan (ainsi que `test_av1_routes_avis_emprunteur_vers_preteur_inchangees`) en réutilisant le style de `tests/test_avis.py`.
  > - Lance `pytest tests/test_avis_emprunteur.py tests/test_avis.py` et affiche le résultat.
- **Vérification post-étape :**
  - `docker compose run --rm backend pytest tests/test_avis_emprunteur.py tests/test_avis.py` : **58 passed, 3 warnings** (`41` dans `test_avis_emprunteur.py` + `17` dans `test_avis.py`).

---

## Étape 4 — Intégration frontend `mon-espace` et tests — `6badb12`

- **Commit :** `6badb12` — `feat(avis-emprunteur): integration frontend mon-espace et tests` (`9 files changed, 500 insertions(+), 16 deletions(-)`)
- **Fichiers modifiés/créés :**
  - `frontend/app/api_client.py` (+21)
  - `frontend/app/routers/mon_espace.py` (+102/-16 env. sur le diff global)
  - `frontend/app/routers/reservations.py` (+47)
  - `frontend/app/templates/auth/connexion.html` (+3, alerte `session_expiree`)
  - `frontend/app/templates/base.html` (+1, bloc `{% block scripts %}`)
  - `frontend/app/templates/mon_espace.html` (+90)
  - `frontend/app/static/mon-espace.js` (nouveau, 12 lignes)
  - `frontend/tests/test_api_client.py` (+30)
  - `frontend/tests/test_mon_espace_flow.py` (+210)
- **Prompt envoyé (mode `Agent`) :**
  > Implémente **uniquement l'Étape 4** de `docs/features/avis-emprunteur/plan.md` : l'intégration frontend dans `mon-espace` et les tests frontend associés.
  >
  > Contraintes :
  > - Commence par relire les fichiers existants de `mon-espace` et de la fonctionnalité `avis` V1 côté frontend (templates Jinja2, CSS/JS et tests existants) pour respecter strictement le style, les conventions de nommage et la gestion des erreurs/jetons JWT déjà en place.
  > - Ne modifie ni les routes/services backend, ni l'affichage ou le formulaire `avis` V1 (prêteur noté par l'emprunteur).
  > - Appelle `GET /mon-espace/avis-emprunteurs` avec le JWT courant pour récupérer `avis_par_reservation` et `reputations_par_emprunteur` (gère proprement les dictionnaires vides sans erreur console ni UI cassée).
  > - Pour chaque réservation reçue dans `mon-espace` (active ou terminée), affiche la réputation agrégée de l'emprunteur : moyenne arrondie à 1 décimale et nombre d'avis (ou mention claire s'il n'a aucun avis), avec la liste de ses commentaires anonymisés (`note`, `commentaire`, `created_at` uniquement — aucune fuite de données privées ni d'identifiant d'autres prêteurs).
  > - Pour chaque réservation **terminée** du prêteur : si aucun avis emprunteur n'est encore enregistré, affiche un formulaire de dépôt (`note` entière de 1 à 5 obligatoire, `commentaire` facultatif) appelant `POST /reservations/{reservation_id}/avis-emprunteur` ; sinon affiche l'avis déjà déposé en lecture seule (sans possibilité de modification ni suppression).
  > - Protège tout affichage texte (commentaires saisis) contre le XSS (échappement Jinja2 / `textContent`, jamais de `innerHTML` brut sur des données utilisateur).
  > - Gère proprement les retours d'erreur (`401`, `403`, `404`, `409`, `422`) avec un message clair côté interface et empêche les doubles soumissions.
  > - Ajoute les tests frontend couvrant l'Étape 4 du plan sans casser les tests frontend existants (les 34 tests existants doivent rester verts).
  > - Lance la suite de tests frontend et affiche le résultat exact.
- **Vérifications post-étape :**
  - `python -m unittest discover -s tests` (dans `frontend/`) : **Ran 45 tests in 0.488s — OK** (`34` tests V1 + `11` nouveaux).
  - Recherche `innerHTML|outerHTML|insertAdjacentHTML|document\.write|\|safe` sur le diff `frontend/` et dans `frontend/app/static/mon-espace.js` : aucune occurrence.
  - Point mineur relevé en revue : `mon-espace.js` désactive bien le bouton submit et pose `aria-busy="true"`, sans garde `dataset.submitting` ni reset sur `pageshow`.

---

## Correction hors périmètre — `ImmatureSignatureError` (JWT) — `31c6bba`

- **Commit :** `31c6bba` — `fix(auth): tolerer 5s de decalage d'horloge (leeway) sur le decodage JWT`
- **Fichier modifié :** `backend/app/core/security.py` (+2 lignes : `JWT_LEEWAY_SECONDS = 5` et `leeway=JWT_LEEWAY_SECONDS` dans `decode_access_token`)
- **Mode d'intervention :** **diagnostic et correctif manuels** (non délégués à Copilot).
- **Constat initial sur la suite complète backend :**
  - Run 1 : `126 passed, 1 error` — `tests/test_permissions.py::test_delete_item_matrix` (`401` au lieu de `201` sur `client_alice.post("/items")`).
  - Run 2 : `126 passed, 1 error` — `tests/test_avis.py::test_ac_02_1_emprunteur_depose_avis_apres_cloture` (`401` au lieu de `201` sur `client_bob.post("/reservations")` à `tests/conftest.py:182`).
  - `tests/test_permissions.py` seul (`15/15`) et avec `tests/test_avis_emprunteur.py` (`56/56`) passaient.
- **Instrumentation de lecture seule exécutée dans le conteneur `backend` (`PyJWT 2.15.1`, `JWT_EXPIRE_MINUTES=60`, `JWT_SECRET_len=64`) :**
  - Run 1 : `127 passed`
  - Run 2 : `126 passed, 1 error` (`tests/test_reservations.py::test_ac_03_1_liste_reservations_mine_retourne_celles_de_l_emprunteur`) :
    - `[DIAG decode_error] ImmatureSignatureError: The token is not yet valid (iat) | now=1797694539.577067 | raw={'sub': '174', 'iat': 1797694540, 'exp': 1797698140}`
- **Test d'isolation arrondi PyJWT vs décalage d'horloge :**
  - `input_ts: 1797694539.9` → `encoded: {'sub': '1', 'iat': 1797694539, 'exp': 1797694539}` (`PyJWT 2.15.1` tronque vers le bas).
  - Preuve d'un micro-saut arrière d'horloge (~0,42 s) sous Docker Desktop / WSL2 entre la génération et la vérification du jeton.
  - Vérification sur `backend/tests/test_security.py` : aucun test d'expiration courte (`Select-String` vide sur `exp|iat|expired|timedelta|sleep`).
- **Vérification après correctif :**
  - `docker compose run --rm backend pytest` (Run 1) : **127 passed, 3 warnings in 30.91s**.
  - `docker compose run --rm backend pytest` (Run 2) : **127 passed, 3 warnings in 31.57s**.
  - Note mineure : `JWT_LEEWAY_SECONDS = 5` a été inséré entre les constantes PBKDF2 plutôt que sous `JWT_ALGORITHM = "HS256"` (sans impact fonctionnel).

---

## Étape 5 — Revue finale (`review.md`)

- **Statut :** exécutée — revue consignée dans `review.md` (PR #7 mergée), puis alignée sur le format du relecteur et complétée après le test à froid et la PR #9.
- **Prompt transmis (mode `Agent`) :**
  > Rédige `docs/features/avis-emprunteur/review.md` en t'appuyant uniquement sur `git diff main...HEAD`, `git log --oneline main..HEAD`, `docs/features/avis-emprunteur/fiche.md` et `docs/features/avis-emprunteur/plan.md`.
  >
  > Contraintes :
  > - Ne modifie aucun fichier de code ni `RETROSPECTIVE.md`.
  > - Structure la revue avec : résumé des commits (`2ad6e50` à `31c6bba`), périmètre vérifié (`git diff main...HEAD --stat`), conformité aux critères d'acceptation (`AC-*`), sécurité (JWT, isolation des données privées d'autres prêteurs, absence de `innerHTML`/`|safe`), migration réversible (`a41c7d9e2b63` ↔ `63b548f6afaa`), non-régression V1 (`avis` inchangé).
  > - Utilise uniquement ces résultats vérifiés : backend **127 passed, 3 warnings** sur 2 exécutions consécutives (**41** nouveaux tests dans `tests/test_avis_emprunteur.py` + **86** tests V1 inchangés) ; frontend **45 tests OK** (**34** V1 + **11** nouveaux).
  > - Mentionne honnêtement :
  >   1. Le `401` intermittent diagnostiqué (`ImmatureSignatureError` sur `iat` avec ~0,42 s de recul d'horloge WSL2/Docker) et corrigé à part dans `31c6bba` (`JWT_LEEWAY_SECONDS = 5` dans `backend/app/core/security.py`).
  >   2. Les points mineurs non bloquants restés en l'état : absence de garde `dataset.submitting` / reset `pageshow` dans `mon-espace.js`, `JWT_LEEWAY_SECONDS` placé près des constantes PBKDF2, `prompts.md` ajouté dans le commit final plutôt que dans `2ad6e50`.
  >   3. Que le parcours complet dans le navigateur n'a pas encore été validé manuellement s'il reste à faire.