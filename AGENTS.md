# GearShare — instructions pour les agents

Prêt de matériel entre étudiants. Trois services Docker : `frontend` → `backend` → `db`.

## Stack et arborescence

- `backend/` : Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 17.
  - `app/routers/` : HTTP seulement ; `app/schemas/` : validation Pydantic.
  - `app/services/` : règles métier et autorisations ; lève les exceptions de `app/core/exceptions.py`.
  - `app/repositories/` : requêtes SQLAlchemy, `flush()` mais jamais `commit()`.
  - `app/models/` : tables ; `alembic/versions/` : migrations ; `tests/` : pytest.
- `frontend/` : FastAPI + Jinja2. Parle au backend uniquement par `app/api_client.py`.
  - Aucun JavaScript, une seule feuille de style ; dates et prix par les filtres `jour` et `euros`.
- `docs/features/<nom>/` : fiche et plan de chaque feature ; `docs/templates/` : leurs modèles.

## Commandes

```bash
docker compose up --build -d                     # démarrer (migrations comprises)
docker compose exec backend pytest -q            # tests ; -k test_ac_02 pour une story
docker compose exec frontend pytest -q           # pages, avec une fausse API
docker compose run --rm lint                     # ruff
docker compose exec backend alembic revision --autogenerate -m "..."   # puis relire le fichier
docker compose exec backend alembic upgrade head
docker compose exec backend alembic check        # modèles et migrations concordent
```

## Conventions

- Code, messages et documents en français. Lignes de 110 caractères au plus.
- Une règle qui ne dépend que des données reçues va dans le schéma (`422`) ; une règle qui dépend de
  l'état stocké va dans le service ; si la base peut la garantir, elle a aussi une contrainte **nommée**.
- Schémas d'entrée : `extra="forbid"`. Schémas de sortie : jamais d'email d'un tiers ni de hash.
- Codes : `201` création, `401` sans jeton valide, `403` pas le droit, `404` absent, `409` conflit
  d'état, `422` donnée invalide. La traduction exception → code est dans `app/main.py`.
- Les routes d'écriture prennent `CurrentUser`.
- Tests d'un critère d'acceptation : `test_ac_<story>_<critère>_<ce_qui_est_vérifié>`.
  Toute nouvelle route a ses cas dans la matrice de `tests/test_autorisation.py`.

## Interdits

- Aucun secret dans le code ni dans un commit ; `.env` n'est jamais commité.
- Ne jamais modifier une migration déjà fusionnée : en créer une nouvelle, avec son `downgrade`.
- Ne jamais lire une identité (`owner_id`, `borrower_id`, auteur) dans le corps d'une requête.
- Ne pas adapter un test pour le faire passer : si la règle a changé, la fiche doit le dire.
- Ne pas toucher un fichier absent de l'étape du plan sans l'expliquer.

## Terminé, c'est

Tests, lint et `alembic check` au vert ; chaque critère de la fiche a son test ; le parcours a été joué
dans l'application lancée ; un commit par étape du plan.
