# Review Architecture : Verticale Reservations

| Point de contrôle | OK / KO | Ce que j'ai corrigé / vérifié |
| :--- | :--- | :--- |
| Aucun SQL ni requête SQLAlchemy dans le router | OK | Le routeur n'importe pas les modèles, il appelle uniquement `ReservationService`. |
| Aucune HTTPException dans le service | OK | Le service lève uniquement `NotFoundError` et `ConflictError` issues de `app.core.exceptions`. |
| Aucun commit() dans le repository | OK | Le repo utilise `self.db.add()` et `self.db.flush()`. Le commit est géré par la dépendance `get_db`. |
| `response_model` sur les 4 routes | OK | `ReservationRead` et `list[ReservationRead]` sont bien spécifiés sur les `@router`. |
| Schéma de lecture construit depuis l'objet SQLAlchemy | OK | `model_config = ConfigDict(from_attributes=True)` ajouté dans `ReservationRead`. |
| La requête couvre les cinq cas, y compris l'englobant | OK | La logique `debut < fin_demandée AND fin > debut_demandée` couvre tous les cas en une seule vérification. |
| Pas de f-string dans une requête SQL | OK | Utilisation exclusive de l'ORM SQLAlchemy (`.filter()`). |
| Pas de N+1 sur GET /reservations | OK | Aucune relation "lazy" n'est requêtée dans la boucle de liste. |
| Migration relue, `downgrade()` testé | OK | Modèle inchangé par rapport à l'étape 2, aucune nouvelle migration requise. |
| Aucune dépendance ajoutée sans justification | OK | Aucun nouvel import de librairie externe n'a été fait pour cette verticale. |