# GearShare

GearShare est une application web de partage et d'emprunt d'objets entre particuliers. Le dépôt
contient une API backend, une interface web et une base PostgreSQL, lancées ensemble avec Docker
Compose.

## Stack technique

- **Backend :** Python, FastAPI, Pydantic et SQLAlchemy 2.0, organisé en couches
  (routeurs, services, repositories et modèles).
- **Base de données :** PostgreSQL 17 ; Alembic applique les migrations au démarrage.
- **Frontend :** application web Python avec templates Jinja2.
- **Exécution :** Docker Compose orchestre PostgreSQL, les migrations, le backend et le frontend.

## Fonctionnalités livrées

- **Avis et réputation :** clôturer un prêt, laisser un avis après un prêt terminé et consulter
  la note moyenne du prêteur sur une annonce. Voir la
  [documentation de la fonctionnalité Avis](docs/features/avis/).
- **Recherche et filtrage du catalogue :** chercher les annonces par mot-clé dans leur titre et
  leur description, avec une recherche publique et des états de résultats explicites. Voir la
  [documentation de la recherche d'annonces](docs/features/recherche-items/).
- **Mon espace :** retrouver ses annonces et réservations, suivre leur statut et accéder aux
  actions disponibles selon son rôle. Voir la
  [documentation de Mon espace](docs/features/mon-espace/).

## Démarrage à froid

Depuis la racine du dépôt, créez le fichier de configuration local si nécessaire :

```sh
cp .env.example .env
```

Sur Windows (PowerShell) :

```powershell
Copy-Item .env.example .env
```

Démarrez ensuite la stack :

```sh
docker compose up -d --build
```

Pour repartir d'une base vierge et reconstruire la stack (cette commande supprime aussi les
volumes Docker, donc les données locales de la base) :

```sh
docker compose down -v && docker compose up -d --build
```

Configurez les valeurs de `.env` pour votre environnement ; les valeurs d'exemple ne conviennent
qu'à un usage local.

Le service `migrate` attend que PostgreSQL soit prêt et applique les migrations avant le
démarrage du backend. L'interface est disponible sur
[http://localhost:8080](http://localhost:8080) et la documentation interactive de l'API sur
[http://localhost:8000/docs](http://localhost:8000/docs).

## Tests

Après le démarrage de la stack, lancez les tests depuis la racine du dépôt :

```sh
docker compose exec backend pytest
docker compose exec frontend python -m unittest discover -s tests
```

## Documentation du projet

- [Rétrospective du développement en autonomie](RETROSPECTIVE.md)
- [Fiches, plans et relectures des fonctionnalités](docs/features/)