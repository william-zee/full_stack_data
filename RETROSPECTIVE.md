# Rétrospective — Réalisation de GearShare en autonomie

## 1. Organisation du travail en solo

Le projet a été réalisé en autonomie : une seule personne a cadré les besoins, arbitré les choix,
intégré les fonctionnalités et assumé la validation finale. Les agents personnalisés ont servi à
structurer le travail, pas à remplacer ces responsabilités.

Le flux suivi pour chaque fonctionnalité était le suivant :

1. **`fiche-feature`** : clarifier le problème, les utilisateurs concernés, le périmètre et les
   critères d'acceptation dans une fiche dédiée.
2. **`planificateur`** : transformer la fiche validée en étapes techniques et en fichiers à
   modifier, sans toucher au code.
3. **Agent en mode `Agent`** : implémenter le plan par lots, en respectant les conventions
   d'architecture et les consignes de `AGENTS.md`.
4. **`relecteur`** : comparer le diff à la fiche, au plan et aux conventions, puis consigner les
   défauts et points de vigilance dans les documents de la fonctionnalité.
5. **Validation humaine** : vérifier les choix proposés, examiner les corrections, exécuter les
   tests et décider si le résultat peut être considéré comme livré.

Les fiches, plans, prompts et rapports de relecture gardent une trace des décisions et des
itérations dans [docs/features/](docs/features/).

### Répartition des outils

- **GitHub Copilot** (modes Ask / Plan / Agent, agents `planificateur` et `relecteur`, skill `fiche-feature`) : cadrage, planification, implémentation incrémentale et relectures des fonctionnalités (`avis`, `recherche-items`, `mon-espace`, `avis-emprunteur`).
- **Claude** : passe de vérification externe du dépôt en décembre 2026 (section 5) et commit `0792b13` (branche `fix/retours-revue`, auteur/co-auteur `Claude Sonnet 5.5` — corrections issues de la relecture et nettoyage d'imports).
- **Validation humaine** : cadrage, arbitrages de périmètre, diagnostic et correctif manuel du bug JWT (`31c6bba`), vérification à froid sur clone vierge et validation des PR.

## 2. Erreurs de génération et corrections en relecture

- **Routeur non enregistré :** un routeur livré dans son propre fichier n'était pas accessible,
  car il n'était pas importé et enregistré avec `include_router` dans `backend/app/main.py`.
  La relecture à l'intégration a permis de repérer puis corriger cet oubli avant de livrer
  l'endpoint.
- **Contrats Pydantic et filtres API :** pour « Mon espace », les premières propositions ne
  couvraient pas complètement les données nécessaires aux deux rôles : le schéma
  `ReservationRead` n'exposait pas `borrower_id`, et les lectures `GET /items` et
  `GET /reservations` ne proposaient pas encore les filtres personnels requis. La correction a
  adapté le schéma et les filtres côté serveur à partir de l'identité authentifiée, puis vérifié
  la pagination et le comportement des lectures sans filtre. Le filtrage de données personnelles
  n'est ainsi pas confié au navigateur.
- **Interaction entre avis, réservations et templates :** l'ajout du parcours d'avis a exposé un
  cas d'erreur `500` sur un conflit de réservation : le template de détail attendait une valeur
  `reputation` absente du contexte d'erreur. La relecture a conduit à centraliser la préparation
  du contexte avec `get_item_detail_context`, à activer `StrictUndefined` pour détecter les
  variables manquantes et à ajouter des tests frontend.
- **Conflits d'intégration entre fonctionnalités :** « Mon espace » devait s'appuyer sur les
  actions de réservation et le parcours d'avis déjà livrés, sans dupliquer leur logique. La
  solution a réutilisé ces parcours existants et coordonné les filtres serveur, le lien vers le
  détail de l'annonce et les retours après action. La relecture croisée a néanmoins identifié un
  cas restant : après un conflit de clôture depuis « Mon espace », le retour se faisait vers le
  détail plutôt que vers « Mon espace ». Ce défaut a été corrigé lors de la passe suivante
  (`fix/retours-revue`) : un conflit `409` redirige désormais vers `/mon-espace?erreur=409`, avec
  un test dédié dans `frontend/tests/test_mon_espace_flow.py`.
- **Recherche SQL :** la relecture a aussi relevé que `%` et `_` saisis dans un terme étaient
  interprétés comme des jokers SQL `LIKE`. Ce point a été corrigé lors de la passe suivante
  (`fix/retours-revue`) par échappement de `\`, `%` et `_` avec `escape="\\"` dans
  `backend/app/repositories/item.py`, accompagné de tests paramétrés dans
  `backend/tests/test_items.py`.
- **Démarrage à froid :** après suppression des volumes, les tests backend échouaient si la base
  de test n'existait pas encore ; les tests frontend ne trouvaient pas leur dossier `tests` dans
  l'image. Le scénario a été reproduit, puis la création de la base de test dans
  `backend/tests/conftest.py` et la copie des tests dans `frontend/Dockerfile` ont été ajoutées.

Les rapports détaillés sont disponibles dans les dossiers des fonctionnalités
[Avis](docs/features/avis/), [recherche](docs/features/recherche-items/),
[Mon espace](docs/features/mon-espace/) et [Avis emprunteur](docs/features/avis-emprunteur/).

## 3. Ce que l'IA accélère — et ce qui demande une validation humaine

L'IA a surtout accéléré la mise en forme des fiches et des plans, le repérage des fichiers
concernés, le code répétitif entre les couches, la rédaction de cas de tests et l'exploration de
plusieurs solutions. Les agents spécialisés ont rendu le processus plus lisible et ont permis de
faire relire un changement à la lumière de critères préalablement écrits.

La validation humaine reste indispensable pour :

- décider du besoin réel, des limites du MVP et des compromis fonctionnels ;
- vérifier que les routes sont réellement enregistrées, que les contrats API sont cohérents entre
  frontend et backend, et que les règles d'accès reposent sur l'identité du JWT ;
- lire les tests et les erreurs réelles plutôt que de se fier à une réponse d'agent ou à un
  compte rendu de réussite ;
- repérer les régressions d'intégration entre fonctionnalités, notamment dans les états d'erreur
  et les templates ;
- arbitrer les défauts soulevés en relecture et assumer explicitement ceux qui restent ouverts.

Un plan ou une suite de tests générés ne prouvent pas à eux seuls que le comportement attendu
existe : le code, les assertions et le parcours effectif doivent être vérifiés.

### Arbitrages, recadrages et itérations notables

- **Refus d'un alias `/login` et cadrage strict (`mon-espace`) :** la demande initiale évoquait
  une redirection vers `/login`, mais la route existante `/connexion` a été conservée sans créer
  d'alias `/login`. Le périmètre a également été maintenu fermé (pas de migration, pas de nouvelle
  route API, exclusion de l'édition/suppression d'annonce, du profil et des statistiques avancées)
  avec un filtrage serveur indépendant par rôle (`owner_id` / `borrower_id`). Un premier passage
  de tests frontend exécuté sur l'ancienne image Docker a aussi demandé d'aligner l'assertion sur
  `/connexion?suivant=/mon-espace` puis de reconstruire les images.
- **Ajustement manuel du plan et itérations (`avis`) :** le plan produit par `planificateur` a
  dû être corrigé manuellement sur les chemins de fichiers (`backend/app/` et `backend/tests/`),
  et la fonctionnalité a demandé 5 étapes incrémentales suivies d'une passe de stabilisation
  (doublon `ItemRead`, fixture de session dans `test_reservations.py`, contexte d'erreur `409`
  dans `items/detail.html` et tests frontend).
- **Clarification d'un cas limite avant implémentation (`recherche-items`) :** le suivi a demandé
  5 prompts distincts (fiche, plan, décision sur la longueur, implémentation, relecture) ; un
  arbitrage explicite a dû préciser le comportement de `strip()` avant la limite de 100 caractères
  (filtre ignoré si vide après `strip()`, erreur `422` au-delà de 100 caractères).

## 4. Améliorations envisagées

- *(Traité dans `fix/retours-revue`)* La redirection après un conflit `409` de clôture depuis
  « Mon espace » et l'échappement des jokers `%`, `_` et `\` dans la recherche sont désormais
  corrigés et testés.
- Compléter les tests d'intégration couvrant un parcours complet entre catalogue, réservation,
  clôture, avis et « Mon espace », en complément des tests backend et frontend unitaires.
- Ajouter une vérification automatisée en intégration continue du démarrage avec une base vierge,
  des migrations et des deux suites de tests *(non retenu dans ce dépôt ; la preuve locale repose
  sur la vérification à froid documentée en section 6)*.
- Définir des valeurs de référence et des objectifs mesurables pour évaluer l'usage des
  fonctionnalités livrées, comme proposé dans leurs fiches.
- Prioriser les évolutions après retour des utilisateurs ; pour les avis, la modération et le
  traitement des signalements restent notamment hors du MVP actuel.

## 5. Dernière passe de vérification (décembre 2026)

Une vérification du dépôt avec Claude a relevé ce que mes revues précédentes avaient manqué :
PostgreSQL 15 au lieu de 17, des erreurs 500 sur des saisies invalides, la réservation de son
propre objet et la clôture d'un prêt futur (donc de faux avis possibles).

- Pourquoi je ne l'avais pas vu : mes revues et tests manuels précédents validaient surtout le parcours nominal (publication d'annonce, réservation valide par un autre utilisateur, clôture et avis) et la structure du code, sans tester les caractères spéciaux SQL (`%`, `_`), les cas limites métier (auto-réservation, clôture avant la date de début du prêt) ni la cohérence de la version PostgreSQL dans `docker-compose.yml`.
- Ce que j'ai vérifié moi-même après correction : j'ai relu l'intégralité du diff de la branche `fix/retours-revue`, exécuté les 86 tests backend et 34 tests frontend sous Docker, puis testé manuellement sur `localhost:8080` la recherche avec `%`, le refus d'auto-réservation et le cycle complet d'un prêt démarrant le jour même jusqu'au dépôt de l'avis.
- Ce que je ferais autrement : intégrer systématiquement une grille de cas limites dès la rédaction des fiches et des revues (saisies invalides, jokers SQL en recherche, actions interdites sur ses propres ressources, cohérence temporelle des états) et contrôler les versions d'images dans `docker-compose.yml` dès le démarrage du projet.

## 6. Retour sur `avis-emprunteur` et validation à froid (décembre 2026)

### Diagnostic manuel : `ImmatureSignatureError` sur JWT (`31c6bba`)

- **Symptôme :** échec intermittent en suite complète backend (`126 passed, 1 error` : `401` au lieu de `201` sur des tests qui passaient isolément — `test_delete_item_matrix`, `test_ac_02_1_emprunteur_depose_avis_apres_cloture`, `test_ac_03_1_liste_reservations_mine_retourne_celles_de_l_emprunteur`).
- **Diagnostic (manuel, sans déléguer à Copilot) :** une instrumentation en lecture seule (`PyJWT 2.15.1`) a révélé `ImmatureSignatureError: The token is not yet valid (iat)` avec `now=1797694539.577067` et `iat=1797694540`. Un test d'isolation a confirmé que `PyJWT` tronque `iat` vers le bas, prouvant un micro-saut arrière d'horloge (~0,42 s) sous Docker Desktop / WSL2 entre la création et la vérification du jeton.
- **Correction :** ajout de `JWT_LEEWAY_SECONDS = 5` (`leeway=JWT_LEEWAY_SECONDS`) dans `backend/app/core/security.py` (`31c6bba`), vérifié par deux exécutions complètes consécutives (`127 passed, 3 warnings`).
- **Point mineur assumé :** la constante est placée près des constantes PBKDF2 plutôt que sous `JWT_ALGORITHM`.

### Régression CSS détectée sur clone vierge (PR #8 → PR #9)

- **Symptôme :** lors du test sur clone vierge après le merge des PR #7 et #8 (`049fd09`), la page `/items` s'affichait en HTML brut sans style alors que `frontend/app/static/style.css` répondait bien en `200 OK` (`text/css; charset=utf-8`).
- **Cause :** dans le commit `336e1ca` (PR #8), `frontend/app/static/style.css` commençait directement par le bloc V2 (`/* --- Mon espace (V2 : avis emprunteur & cartes réservations) --- */`), écrasant les règles de base (`:root`, `body`, `main`, barre de navigation, formulaires).
- **Correction :** restauration du `style.css` d'origine (depuis `92725c4`) au-dessus du bloc V2 sur `fix/restore-base-css` (`7e9cde9`), mergée via la PR #9 (`488bc09`).
- **Leçon :** une suite de 45 tests frontend verts ne détecte pas un écrasement CSS ; seul le contrôle visuel après démarrage à froid l'a mis au jour.

### Transparence sur les traces de prompts

Certains prompts initiaux n'ont pas été conservés pendant les sessions (cadrage et étape 1 d'`avis-emprunteur`) et `docs/features/avis/prompts.md` a été rédigé comme une synthèse a posteriori plutôt qu'un journal verbatim. Plutôt que de fabriquer de faux prompts, ces limites sont explicitement indiquées dans chaque fichier.

### Validation à froid avant rendu (19 décembre 2026)

Sur un clone vierge temporaire (`cp .env.example .env`, base PostgreSQL neuve, `docker compose up -d --build`), puis nettoyé après validation et retour sur `main` (`488bc09`) :

- `docker compose exec backend alembic current` → `a41c7d9e2b63 (head)`.
- `docker compose run --rm backend pytest` → **127 passed, 3 warnings** en 23,77 s (`41` tests `avis-emprunteur` + `86` V1).
- `python -m unittest discover -s tests` (dans `frontend/`) → **45 tests OK** en 0,389 s (`11` nouveaux + `34` V1).
- `backend/Dockerfile` ne copie pas `alembic/` ni `tests/` : le lancement des migrations et de `pytest` dépend du volume `./backend:/code` de `docker-compose.yml`.
- Contrôle visuel effectué sur `/items` (ce qui a détecté puis validé la correction CSS) ; le parcours interactif complet sur `/mon-espace` (clôture, dépôt d'un avis emprunteur, rechargement) reste à confirmer manuellement si non exécuté.
