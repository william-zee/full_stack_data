# Retour d'expérience — Développement assisté par agent (GearShare)

## 1. Démarche mise en place
- **Garde-fous (`AGENTS.md`) :** architecture en couches (`routers` -> `services` -> `repositories` -> `models`), contraintes SQL nommées et validation `pytest` obligatoire à chaque étape.
- **Séparation des rôles :** `planificateur` (lecture seule) pour le plan, mode `Agent` par lots atomiques, et `relecteur` pour l'audit final avant fusion.

## 2. Où l'agent s'est trompé et comment nous l'avons corrigé
1. **Chemins théoriques dans le plan (`backend/` au lieu de `backend/app/`) :** repéré avant le code via `find backend` et corrigé dans `AGENTS.md` et `plan.md`.
2. **Erreur `500` frontend masquée par les tests backend verts :** les 57 tests API passaient, mais un test manuel sur un objet indisponible (`409`) a déclenché `UndefinedError: 'reputation' is undefined` sur `items/detail.html`. Corrigé via `get_item_detail_context`, l'activation de `StrictUndefined` dans Jinja2 et l'ajout de 12 tests frontend.
3. **Doublon de schéma (`ItemRead`) :** repéré à la relecture du `git diff` dans `backend/app/schemas/item.py` et fusionné sans casser le socle initial.
4. **Test de démarrage à froid (`docker compose down -v`) :**
   - *Constat :* sur un volume PostgreSQL vierge, `pytest` échouait car la base de test n'existait pas encore (`OperationalError`), et `unittest` côté frontend ne trouvait pas le dossier `tests` absent du `Dockerfile`.
   - *Détection et correction :* simulation du scénario d'évaluation à froid, ajout d'une création automatique de la base de test dans `backend/tests/conftest.py` alignée sur `DATABASE_URL`, et ajout de `COPY tests ./tests` dans `frontend/Dockerfile`.
