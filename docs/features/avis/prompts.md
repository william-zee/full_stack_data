# Traces des prompts et itérations — Fonctionnalité `avis`

- **Outil :** GitHub Copilot (skill `fiche-feature`, agents `planificateur` et `relecteur`, mode `Agent`).
- **Statut des traces :** **synthèse reconstituée a posteriori** — les prompts bruts exacts et échanges complets des sessions initiales de la fonctionnalité `avis` n'ont pas été conservés (les points ci-dessous résument les étapes réellement exécutées sans fabriquer de citations verbatim).

1. **Fiche feature (`skill: fiche-feature`) :** génération de `docs/features/avis/fiche.md` (US-01 clôture, US-02 avis immutable, US-03 réputation publique).
2. **Planification (`agent: planificateur`) :** découpage en 5 étapes dans `docs/features/avis/plan.md`, suivi d'un ajustement manuel des chemins (`backend/app/` et `backend/tests/`).
3. **Implémentation incrémentale (`mode: Agent`) :**
  - Étape 1 : `PATCH /reservations/{id}/cloturer` + ajustement de la fixture de session dans `test_reservations.py` (`4 passed`).
  - Étape 2 : modèle `Avis`, contraintes SQL et migration Alembic réversible.
  - Étape 3 : `POST /reservations/{id}/avis`, repository, service et tests d'immutabilité.
  - Étape 4 : calcul et exposition publique de la réputation sur `/items`.
  - Étape 5 : intégration Jinja2 avec lecture backend minimale (`peut_cloturer`, `peut_deposer_avis`, `avis`) pour persister l'état après rechargement.
4. **Relecture & stabilisation (`agent: relecteur` + `mode: Agent`) :** contrôle de conformité, suppression du doublon `ItemRead`, correction du contexte `items/detail.html` en cas d'erreur `409` et ajout des tests frontend.