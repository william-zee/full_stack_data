# Revue des migrations Alembic : Le piège du renommage

## 1. La migration générée automatiquement
Lors du renommage de l'attribut `tarif_jour` en `prix_jour` dans le modèle `Item`, la commande `alembic revision --autogenerate` a produit les opérations suivantes :
- `op.drop_column('items', 'tarif_jour')`
- `op.add_column('items', sa.Column('prix_jour', sa.Numeric(precision=8, scale=2), nullable=False))`

Alembic n'a pas détecté un renommage, mais a interprété la suppression d'une ancienne colonne couplée à la création d'une nouvelle.

## 2. Ma prédiction
Si cette migration avait été appliquée telle quelle en production :
- **Perte de données (Data Loss) :** L'opération `drop_column` aurait détruit définitivement les tarifs de tous les objets existants dans la base de données.
- **Blocage SQL :** L'opération `add_column` ajoutant une colonne avec une contrainte `NOT NULL` (`nullable=False`) sur une table contenant déjà des données, PostgreSQL a rejeté la transaction (`NotNullViolation`) pour protéger l'intégrité de la base.

## 3. La correction manuelle
Pour effectuer un vrai renommage sans altérer les données existantes, les instructions de suppression et d'ajout ont été remplacées par la méthode de renommage natif d'Alembic :

**Dans la fonction `upgrade()` :**
```python
op.alter_column('items', 'tarif_jour', new_column_name='prix_jour')
```

**Dans la fonction `downgrade()` (pour garantir la réversibilité) :**
```python
op.alter_column('items', 'prix_jour', new_column_name='tarif_jour')
```

## Justification : Gestion des exceptions
J'ai opté pour un gestionnaire d'exceptions global dans `main.py` plutôt qu'un bloc `try/except` dans chaque route. Cela garantit le principe de responsabilité unique (SRP) : le service gère le métier en levant des erreurs agnostiques, le routeur achemine la donnée, et FastAPI traduit globalement ces erreurs métiers en codes HTTP de façon centralisée et uniforme, évitant la duplication de code dans tous les routeurs.

Avant correction du N+1 : le code générait 42 requêtes (1 pour les items + 41 en Lazy Loading pour les propriétaires). Après correction avec joinedload : 2 requêtes (1 SELECT 1 de ping + 1 requête principale).
## Justification 
1. Que se passe-t-il au deuxième docker compose up, quand la base est déjà à jour ?
Dans les deux options, Alembic va interroger la table alembic_version dans PostgreSQL. Il verra que le hash correspond déjà à la dernière migration (head). Il n'exécutera aucune requête SQL de modification (DDL) et s'arrêtera avec un code de succès (0). L'API démarrera ensuite normalement. L'opération est très rapide.

2. Si une migration échoue, que voit-on dans docker compose ps et dans les logs ? Le backend démarre-t-il quand même ?

Avec l'Option 1 (entrypoint.sh) : Le script shell échoue. Le conteneur backend s'arrête immédiatement et apparaît en Exited (1) dans docker compose ps. Le backend ne démarre pas.

Avec l'Option 2 (service migrate) : Le conteneur migrate échoue et passe en Exited (1). À cause de la règle depends_on: condition: service_completed_successfully, Docker Compose bloque la séquence : le conteneur backend ne démarre jamais. Dans les logs, on verra l'erreur SQL d'Alembic issue du service migrate.

3. En production, que se passerait-il si trois instances du backend démarraient en même temps sur une base pas encore migrée ?

Avec l'Option 1 : Les trois instances lanceraient alembic upgrade head en parallèle. C'est une race condition (accès concurrent). Elles essaieraient de modifier le schéma (DDL) et d'écrire dans la table alembic_version en même temps, ce qui provoquerait des conflits de verrouillage (locks) ou des plantages.

Avec l'Option 2 : L'orchestrateur lancerait le service migrate une seule et unique fois. Les trois instances du backend attendraient sagement que ce job unique se termine avec succès avant de démarrer. C'est totalement sécurisé.
4. Votre backend tourne en --reload pendant le développement : votre option fonctionne-t-elle toujours ?
Oui, les deux options fonctionnent très bien avec le --reload. Le flag --reload d'Uvicorn redémarre uniquement le processus Python (le serveur web) à l'intérieur du conteneur lorsque le code source change. Il ne redémarre pas le conteneur lui-même. Par conséquent, l'entrypoint.sh (Option 1) ou le service migrate (Option 2) ne sont pas re-déclenchés à chaque sauvegarde de fichier.

Justification :
Nous choisissons l'approche par service dédié car elle est plus robuste et s'aligne sur les standards de production et d'orchestration cloud (séparation des préoccupations). Confier la migration à un conteneur éphémère garantit que la modification du schéma de la base de données (infrastructure) est totalement découplée du lancement du serveur web (applicatif). Cela élimine les risques de conflits d'accès concurrents lors d'un scale-out (mise à l'échelle horizontale avec plusieurs instances du backend) et permet un échec propre et lisible si la base de données ne peut pas être migrée.

### Modifications du frontend (Étape 6.4)

**Changement de contrat de l'API :**
La route `POST /items` exige désormais un champ `owner_id` (clé étrangère `NOT NULL` vers `users`). Sans ce champ, le backend rejette la requête avec une erreur `422`.

**Modifications dans `frontend/` :**
- Fichier `frontend/app/routers/items.py` (route `create_item`) : ajout provisoire de `"owner_id": 1` dans le dictionnaire envoyé à `api_client.create_item()` (marqué `# TODO séance 5`).