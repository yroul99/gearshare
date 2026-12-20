# GearShare

Plateforme de prêt de matériel entre étudiants : publier du matériel, trouver celui qui est libre aux
dates voulues, le réserver, suivre ses emprunts et ses prêts, laisser un avis. Projet du module
*Fullstack data application* (ESIEE, E5), réalisé individuellement par Yoan Roul avec des agents de code.

## Démarrer

Il faut Docker et Docker Compose, rien d'autre.

```bash
git clone https://github.com/yroul99/gearshare.git
cd gearshare
cp .env.example .env
docker compose up --build
```

| Service | Adresse |
|---|---|
| Application | <http://localhost:8080> |
| Documentation de l'API | <http://localhost:8000/docs> |

Le catalogue est vide au départ. Pour découvrir l'application avec des annonces, des prêts et des avis,
dans un second terminal :

```bash
docker compose exec backend python -m app.demo    # crée trois comptes et affiche leur mot de passe
```

Les migrations sont appliquées automatiquement avant le démarrage du backend. Avant tout usage hors
de votre machine, remplacez `JWT_SECRET` dans `.env` par le résultat de `openssl rand -hex 32`.

## Architecture

```text
frontend (FastAPI + Jinja2, :8080) ──HTTP/JSON──► backend (FastAPI, :8000) ──SQL──► PostgreSQL 17
```

Le frontend n'accède jamais à la base : il passe uniquement par l'API. Le backend est organisé en
couches, dans `backend/app/` :

| Couche | Rôle |
|---|---|
| `routers/` | HTTP : routes, codes de statut, schémas d'entrée et de sortie |
| `services/` | Règles métier et autorisations, sans rien connaître de HTTP |
| `repositories/` | Requêtes SQLAlchemy |
| `models/` | Tables et contraintes ; migrations dans `backend/alembic/` |

## Vérifier

Avec les services démarrés :

```bash
docker compose run --rm lint                                  # ruff
docker compose exec backend pytest --cov=app                  # tests de l'API, sur une base séparée
docker compose exec frontend pytest                           # tests des pages, avec une fausse API
docker compose exec backend alembic check                     # modèles et migrations concordent
```

Ces vérifications sont rejouées par la [CI](.github/workflows/ci.yml) sur chaque pull request.

## Documentation

| Document | Contenu |
|---|---|
| [AGENTS.md](AGENTS.md), [.claude/](.claude/) | Instructions, skill et agents utilisés pour développer |
| [docs/features/avis/](docs/features/avis/) | Avis sur les prêts terminés : fiche, plan, review |
| [docs/features/mon-espace/](docs/features/mon-espace/) | Mes emprunts, mes prêts, mes annonces : fiche, plan, review |
| [docs/features/recherche/](docs/features/recherche/) | Recherche par dates, mot et tarif : fiche, plan, review |
| [docs/features/refonte-front/](docs/features/refonte-front/) | Nouvelle interface, calendrier, données de démonstration : fiche, plan, review |
| [docs/retour-experience.md](docs/retour-experience.md) | Ce que j'ai décidé, où l'agent s'est trompé, ce que je ferais autrement |
| [docs/securite.md](docs/securite.md) | Qui a le droit de quoi, décisions sur le JWT et les mots de passe |
| [docs/choix-migrations.md](docs/choix-migrations.md) | Pourquoi un service `migrate` dans Compose |
| [docs/cas-tests-chevauchement.md](docs/cas-tests-chevauchement.md) | Les cas de chevauchement de créneaux |
| [docs/review-couches.md](docs/review-couches.md), [docs/review-migrations.md](docs/review-migrations.md) | Reviews du code généré en séance 4 |
| [REVIEW.md](REVIEW.md), [SPEC-reservations.md](SPEC-reservations.md), [TESTS.md](TESTS.md) | Séances 1 et 2, tels que rendus à l'époque |
| [tp-db/](tp-db/) | Séance 3 : schéma SQL, requêtes et mesures, indépendant de l'application |
