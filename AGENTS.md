# AGENTS.md — GearShare

## Stack & Arborescence
- **Backend** (`backend/`) : Python, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic, PostgreSQL 17.
- **Frontend** (`frontend/`) : interface web (templates Jinja2 / statiques).
- **Architecture en couches** (`backend/app/` ou `backend/`) :
  - `routers/` : endpoints HTTP, parsing des requêtes et schémas Pydantic uniquement.
  - `services/` : toute la logique métier, règles d'autorisation et orchestration.
  - `repositories/` : requêtes SQLAlchemy et accès aux données.
  - `models/` : modèles ORM SQLAlchemy (contraintes nommées).
  - `schemas/` : validation des entrées/sorties Pydantic.
- **Tests** : `backend/tests/` et `frontend/tests/`.

## Commandes
- **Démarrer la stack** : `docker compose up -d`
- **Lancer les tests (stack démarrée)** : `docker compose exec backend pytest` et `docker compose exec frontend python -m unittest discover -s tests`
- **Créer une migration** : `docker compose run --rm backend alembic revision --autogenerate -m "<message>"`
- **Appliquer les migrations** : `docker compose run --rm backend alembic upgrade head`

## Conventions
- **Logique métier** : exclusivement dans `services/`, jamais dans les routers ni les modèles.
- **Codes HTTP** : `201` création, `200` lecture/mise à jour, `400`/`422` validation, `401` non authentifié, `403` violation de propriété ou de rôle, `404` ressource introuvable, `409` conflit d'état ou doublon.
- **Nommage des tests** : `test_ac_<story>_<critere>_<description>` (un test par critère d'acceptation).

## Interdits
- Aucun secret, mot de passe ou clé API en dur dans le code (utiliser `.env`).
- Ne jamais modifier une migration Alembic déjà appliquée ; créer une nouvelle révision.
- Ne jamais lire l'identité de l'utilisateur (`user_id`) dans le corps d'une requête ; l'extraire uniquement du jeton JWT courant.