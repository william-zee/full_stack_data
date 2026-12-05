# Plan d’implémentation — Recherche d’annonces

**Fiche :** `docs/features/recherche-items/fiche.md` | **Statut :** validée

## 1. Rappel du périmètre

- **User stories couvertes :** US-01 — rechercher une annonce par mot-clé.
- **Hors plan :** filtres par catégorie, disponibilité ou propriétaire ; tri ; recherche dans d’autres champs ; recherche floue, synonymes et autocomplétion.
- **Base de données :** aucun changement de schéma ni migration. Le titre et la description existent déjà.

## 2. Décisions retenues

- Conserver l’endpoint public `GET /items` et le paramètre facultatif `q`.
- Faire une correspondance partielle insensible à la casse sur le titre **ou** la description.
- Appliquer `strip()` côté service avant la validation et la recherche.
- Si `q` est `None` ou vide après `strip()`, ne pas filtrer le catalogue.
- Si la longueur après `strip()` dépasse 100 caractères, retourner `422` avec un message explicite. Ne pas tronquer.
- Garder la saisie dans le champ du formulaire, y compris si l’API refuse la recherche.
- Différencier une liste vide sans recherche d’une recherche valide sans résultat.
- Ne pas modifier les autorisations : visiteurs et membres peuvent rechercher.

## 3. Étapes

### Étape 1 — Compléter le contrat de recherche backend

**Objectif :** normaliser et valider `q` dans le service, puis appliquer le filtre titre/description dans le repository.

**Fichiers touchés :**

- `backend/app/repositories/item.py`
- `backend/app/services/item.py`
- `backend/app/routers/items.py`
- `backend/app/core/exception.py`
- `backend/app/main.py`
- `backend/tests/test_items.py`

**Changements :**

- Dans `ItemRepository.list`, combiner les recherches `ilike` sur `Item.titre` et `Item.description` avec un `OR`.
- Dans `ItemService.list_items`, nettoyer `q` par `strip()` ; passer `None` au repository si la valeur est vide.
- Refuser avec une exception de validation métier la recherche nettoyée de plus de 100 caractères.
- Mapper cette exception à HTTP `422` dans le gestionnaire global des erreurs. Le détail doit être compréhensible pour l’utilisateur.
- Conserver le contrat public de `GET /items` et les paramètres existants `disponible`, `skip` et `limit`.
- Ajouter des tests unitaires du service et des tests d’intégration de l’endpoint couvrant les deux champs, la casse, les valeurs vides et la limite.

**Tests à écrire dans `backend/tests/test_items.py` :**

- `test_ac_01_1_recherche_insensible_a_la_casse_dans_titre_et_description` : recherche dans les deux champs et vérification de l’accès anonyme et authentifié.
- `test_ac_01_2_recherche_absente_vide_ou_blanc_sans_filtre` : `q` absent, vide ou blanc donne la liste non filtrée.
- `test_ac_01_3_recherche_sans_correspondance_retourne_liste_vide` : une recherche valide sans résultat renvoie `200` et `[]`.
- `test_ac_01_4_limite_de_recherche_apres_strip` : 100 caractères après nettoyage sont acceptés ; 101 sont refusés avec `422`.
- `test_list_items_service_normalise_q_avant_repository` : vérifie que le service transmet la valeur nettoyée.
- `test_list_items_service_refuse_terme_nettoye_superieur_a_100_caracteres` : vérifie que la validation se fait avant l’appel au repository.

**Critères couverts :** AC-01.1, AC-01.2, AC-01.3, AC-01.4.

**Vérification :**

```bash
docker compose run --rm backend pytest -k "test_ac_01_ or test_list_items_service"
```

### Étape 2 — Transmettre la recherche au backend depuis le frontend

**Objectif :** faire passer `q` de la page catalogue au client API et traiter explicitement l’erreur de validation.

**Fichiers touchés :**

- `frontend/app/api_client.py`
- `frontend/app/routers/items.py`
- `frontend/tests/test_api_client.py`
- `frontend/tests/test_items_search.py`

**Changements :**

- Ajouter `q` à `ApiClient.list_items` et le transmettre dans les paramètres de la requête.
- Sur la route GET `/items`, utiliser une chaîne vide quand le paramètre est absent et appeler le client API avec `q`.
- En cas d’erreur API `422`, construire un contexte de page complet avec une liste vide, la saisie conservée et un message explicite. Propager les autres erreurs selon le comportement existant.
- Fournir systématiquement au template `q`, `erreur_recherche` et `recherche_active` pour respecter `StrictUndefined`.

**Tests à écrire :**

- Vérifier le contrat HTTP du client API avec `q`.
- Vérifier que la route passe aussi `q=""` lorsque le paramètre n’est pas présent.
- Vérifier qu’une erreur `422` est rendue avec un message lisible et la saisie conservée.

**Critères couverts :** AC-01.1, AC-01.2, AC-01.4.

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests
```

### Étape 3 — Ajouter le formulaire et les états de résultat du catalogue

**Objectif :** permettre la recherche depuis la page catalogue et différencier ses états vides.

**Fichiers touchés :**

- `frontend/app/templates/items/list.html`
- `frontend/tests/test_items_search.py`

**Changements :**

- Ajouter un formulaire GET avec un champ texte `q`, un bouton « Rechercher » et un lien « Réinitialiser ».
- Préremplir le champ avec la valeur passée au contexte ; conserver l’échappement HTML Jinja.
- Afficher un message dédié si une recherche effective ne retourne aucune annonce.
- Garder le message actuel « Aucun objet pour le moment. » en l’absence de recherche.
- Afficher l’erreur de validation sans présenter la recherche refusée comme une absence de correspondance.

**Tests à écrire :**

- Vérifier le formulaire, la valeur conservée et l’affichage d’un résultat.
- Vérifier le message dédié quand une recherche valide ne retourne rien.
- Vérifier que le message historique du catalogue vide reste visible sans recherche.
- Vérifier l’affichage de l’erreur et la conservation de la saisie en cas de `422`.

**Critères couverts :** AC-01.1, AC-01.2, AC-01.3, AC-01.4.

**Vérification :**

```bash
docker compose run --rm frontend python -m unittest discover -s tests
```

## 4. Traçabilité critères → tests

| Critère | Tests | Étape |
| --- | --- | --- |
| AC-01.1 | `test_ac_01_1_recherche_insensible_a_la_casse_dans_titre_et_description` ; tests client API et formulaire | 1, 2, 3 |
| AC-01.2 | `test_ac_01_2_recherche_absente_vide_ou_blanc_sans_filtre` ; test de route sans paramètre et test d’état vide | 1, 2, 3 |
| AC-01.3 | `test_ac_01_3_recherche_sans_correspondance_retourne_liste_vide` ; test du message dédié | 1, 3 |
| AC-01.4 | `test_ac_01_4_limite_de_recherche_apres_strip` ; tests de service et d’affichage de l’erreur | 1, 2, 3 |

## 5. Migration et retour arrière

- Aucune migration n’est nécessaire ; les données existantes ne changent pas.
- Pour annuler la fonctionnalité, revenir sur les changements applicatifs des étapes 1 à 3. Aucune opération de base de données n’est requise.

## 6. Recette manuelle

1. Ouvrir `/items` sans être connecté et vérifier que le formulaire et toutes les annonces s’affichent.
2. Rechercher un mot présent dans le titre, puis un mot présent uniquement dans la description ; vérifier qu’une différence de casse ne change pas les résultats.
3. Chercher un terme sans correspondance et vérifier le message dédié.
4. Soumettre une valeur vide ou composée d’espaces et vérifier que le catalogue reste non filtré.
5. Soumettre un terme de 100 caractères après `strip()`, puis un terme de 101 caractères après `strip()` ; vérifier respectivement l’acceptation et le message d’erreur `422`.
6. Cliquer sur « Réinitialiser » et vérifier que le catalogue est de nouveau non filtré.
7. Refaire une recherche en étant connecté et vérifier que la recherche reste accessible.
