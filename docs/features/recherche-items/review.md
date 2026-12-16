# Relecture — Recherche d’annonces

**Branche :** `feature/recherche-items`  
**Comparaison :** `git diff main...HEAD`  
**Commit relu :** `f250954` (`feat(items): ajout de la recherche par mot-cle sur le catalogue`)  
**Périmètre :** 13 fichiers modifiés ; worktree propre.

## Défauts relevés

- **Mineur** — [`backend/app/repositories/item.py:17`](../../../backend/app/repositories/item.py#L17) — Les caractères `%` et `_` contenus dans `q` sont interprétés comme des jokers SQL `LIKE`, et non comme des caractères littéraux. Les recherches qui contiennent ces caractères peuvent donc retourner des résultats inattendus. Échapper ces caractères avant d’ajouter les jokers de sous-chaîne et ajouter des tests dédiés.
- **Mineur** — [`frontend/tests/test_items_search.py:23`](../../../frontend/tests/test_items_search.py#L23) — Les quatre tests frontend de recherche ne suivent pas la convention `test_ac_<story>_<critere>_<description>` d’AGENTS.md. Les renommer en indiquant le critère d’acceptation correspondant.

## Points vérifiés conformes

- **Critères d’acceptation :**
  - **AC-01.1 :** la recherche couvre le titre et la description, est insensible à la casse et reste accessible aux visiteurs comme aux membres connectés.
  - **AC-01.2 :** une recherche absente, vide ou composée d’espaces ne filtre pas le catalogue.
  - **AC-01.3 :** une recherche sans résultat renvoie une liste vide à l’API et affiche un message dédié dans le frontend.
  - **AC-01.4 :** 100 caractères après `strip()` sont acceptés ; 101 sont refusés avec HTTP `422` et un message explicite.
- **Architecture et codes HTTP :** le filtre SQL est dans le repository ; la normalisation et la validation sont dans le service ; l’exception métier est mappée à `422`. Le routeur backend ne porte pas de logique métier.
- **Frontend :** le formulaire GET, la conservation de la saisie, le lien de réinitialisation et les états vides distincts sont présents. Les variables attendues par `StrictUndefined` sont fournies ; l’auto-échappement HTML est activé.
- **AGENTS.md et sécurité :** aucune identité utilisateur n’est lue depuis le corps d’une requête. Les routes d’écriture et leurs protections ne sont pas modifiées ; la consultation reste publique.
- **Base de données et périmètre :** aucun changement de schéma ni migration n’est nécessaire. Les changements restent dans le périmètre de la fiche et du plan.
- **Couverture et validation :** les tests backend couvrent chaque critère d’acceptation, et les tests frontend couvrent le formulaire, les résultats, l’état vide et l’erreur de validation. `docker compose run --rm backend pytest -q` : **66 réussis**. `docker compose run --rm frontend python -m unittest discover -s tests` : **16 réussis**. Les avertissements de dépréciation observés ne sont pas bloquants.

## Suivi du 16/12/2026

Jokers `%` et `_` : corrigé avec Claude (échappement dans le repository, test ajouté).
