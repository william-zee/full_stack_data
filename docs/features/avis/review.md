# Revue de code — Fonctionnalité `avis`

## 1. Contrôle automatisé (Agent `relecteur`)
Comparaison de `git diff main...HEAD` face à `docs/features/avis/fiche.md`, `docs/features/avis/plan.md` et `AGENTS.md` :
- **Clôture et dépôt d'avis (US-01 & US-02) :** `PATCH /reservations/{id}/cloturer` réservé au propriétaire sur un prêt `active` (`403`/`409`) ; `POST /reservations/{id}/avis` réservé à l'emprunteur sur un prêt `terminee` (`403`/`409`), sans route `PUT`, `PATCH` ou `DELETE` (immutabilité garantie).
- **Base de données :** migration Alembic réversible (`upgrade` et `downgrade`) avec contraintes nommées (`fk_avis_reservation_id` en cascade, `uq_avis_reservation_id`, `ck_avis_note_range` entre 1 et 5).
- **Réputation publique (US-03) :** moyenne arrondie et compteur d'avis exposés publiquement (`null` et `0` sans avis).

## 2. Corrections post-audit et tests
- Suppression d'une définition dupliquée de `ItemRead` dans `backend/app/schemas/item.py`.
- Correction d'une erreur `500` (`UndefinedError: 'reputation' is undefined`) lors d'un conflit `409` sur réservation, activation de `StrictUndefined` sur Jinja2 et ajout de 12 tests frontend.
- **Validation finale :** 57 tests backend + 12 tests frontend au vert (`0` échec).
