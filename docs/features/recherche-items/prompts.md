# Prompts — Recherche d'annonces

## Prompt 1

> Utilise le skill fiche-feature pour créer la fiche de fonctionnalité dans `docs/features/recherche-items/fiche.md`.
> Besoin : permettre à tout visiteur ou utilisateur connecté de filtrer la liste des annonces par mot-clé (recherche insensible à la casse sur le titre et la description via un paramètre de requête optionnel `?q=...`). Sans paramètre `q` (ou si `q` est vide), toutes les annonces s'affichent comme avant.
> Crée aussi `docs/features/recherche-items/prompts.md` et note ce premier prompt dedans.

## Prompt 2 — Planification

> Lis docs/features/recherche-items/fiche.md ainsi que les fichiers existants dans backend/app (routers, services, repositories des items) et frontend/app (routes et templates de la liste des annonces).
> Rédige le plan d'implémentation détaillé dans docs/features/recherche-items/plan.md, puis ajoute ce prompt dans docs/features/recherche-items/prompts.md.

## Prompt 3 — Décision sur la longueur

> Les 100 caractères maximum sont comptés après suppression des espaces en début et en fin (`strip()`).
> Si `q` est `None` ou devient vide après `strip()`, on ignore le filtre et on renvoie tout le catalogue.
> Si `q` nettoyé dépasse 100 caractères, on renvoie une erreur de validation HTTP `422`.
> Passe le statut de docs/features/recherche-items/fiche.md de « brouillon » à « validée » avec cette précision, puis rédige docs/features/recherche-items/plan.md et trace nos échanges dans docs/features/recherche-items/prompts.md.

## Prompt 4 — Implémentation

> Lis docs/features/recherche-items/fiche.md et docs/features/recherche-items/plan.md, puis implémente le plan en respectant AGENTS.md et l'architecture en couches :
>
> 1. Backend :
>    - Ajoute le filtre optionnel q (insensible à la casse sur titre et description) sur le repository, le service et la route GET /items.
>    - Applique strip() sur q : si vide après strip(), renvoie tout le catalogue ; si len(q.strip()) > 100, renvoie une erreur de validation HTTP 422.
>    - Ajoute les tests unitaires et d'intégration complets dans backend/tests/test_items.py.
> 2. Frontend :
>    - Ajoute un formulaire de recherche (champ texte, bouton Rechercher, lien Réinitialiser) sur la page catalogue.
>    - Transmets q à l'API et passe toujours q (chaîne vide par défaut) ainsi que les éventuelles variables d'erreur au contexte Jinja2 (StrictUndefined est activé).
>    - Ajoute des tests unitaires dans frontend/tests/.
> 3. Validation :
>    - Exécute `docker compose run --rm backend pytest` et `docker compose run --rm frontend python -m unittest discover -s tests` et corrige jusqu'à ce que 100 % des tests passent.
> 4. Documentation :
>    - Mets à jour docs/features/recherche-items/prompts.md en ajoutant les prompts de planification (Prompts 2 et 3), ce prompt d'implémentation (Prompt 4) et un court résumé des fichiers modifiés.

## Résumé des fichiers modifiés

- **Backend :** `backend/app/repositories/item.py`, `backend/app/services/item.py`, `backend/app/routers/items.py`, `backend/app/core/exception.py`, `backend/app/main.py`, `backend/tests/test_items.py`.
- **Frontend :** `frontend/app/api_client.py`, `frontend/app/routers/items.py`, `frontend/app/templates/items/list.html`, `frontend/tests/test_api_client.py`, `frontend/tests/test_items_search.py`.
- **Documentation :** `docs/features/recherche-items/fiche.md`, `docs/features/recherche-items/plan.md`, `docs/features/recherche-items/prompts.md`.

## Prompt 5 — Relecture

> Analyse le `git diff` complet de la branche `feature/recherche-items` par rapport à `main`, ainsi que `docs/features/recherche-items/fiche.md` et `docs/features/recherche-items/plan.md`.
> Rédige le rapport de relecture dans `docs/features/recherche-items/review.md` : conformité aux critères d’acceptation, respect d’AGENTS.md, couverture des tests et points d’attention éventuels.
> Ne modifie pas le code applicatif.
