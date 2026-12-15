# Corrections de conformité et revue technique (15/12/2026)

Revue de conformité par rapport aux critères d'évaluation et vérification complète sous Docker (validée avec GitHub Copilot).

| Point relevé | Correction appliquée |
|---|---|
| Versions Docker (PostgreSQL 15, Python 3.11) | Passage à `postgres:17-alpine` et `python:3.12-slim` (Dockerfiles et documentation) |
| Erreurs `500` sur saisies invalides (tarif négatif, titre > 120 car., champs `null`, `display_name` > 80 car.) | Contraintes Pydantic strictes et validateurs renvoyant `422 Unprocessable Entity` |
| Réservation de son propre objet autorisée | Garde métier dans `ReservationService` renvoyant `409 Conflict` |
| Clôture anticipée d'un prêt non démarré | Garde métier `date_debut > date.today()` (`409 Conflict`) et masquage du bouton dans l'interface |
| Propreté du dépôt | Suppression du code commenté, des fichiers de test vides et de la fiche `reputation` en double (déjà couverte dans `docs/features/avis/`) |

## Adaptation des tests
- Ajout de `backend/tests/test_regles.py` couvrant les validations `422` et les règles métier `409`.
- Adaptation du test de non-duplication dans `backend/tests/test_reservations.py` : insertion directe en base via SQLAlchemy pour vérifier l'absence de doublon sur `/reservations?mine=true` tout en maintenant l'interdiction côté API.

## Arbitrages conservés (périmètre TP 5)
- **Lecture des réservations par tout utilisateur authentifié :** conservée conformément aux exigences du TP 5 afin de permettre l'affichage des créneaux déjà réservés sur une annonce (en production, les informations personnelles de l'emprunteur seraient masquées aux tiers).
- **Suppression en cascade (`ON DELETE CASCADE`) :** conservée pour garantir l'intégrité référentielle PostgreSQL lors de la suppression d'une annonce ou d'un compte (en production, la suppression serait bloquée tant qu'un prêt est actif).