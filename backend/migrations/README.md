# Database migrations

Migrations are explicit, reviewed schema changes. They are never run
automatically when the API starts.

## Configure

Set `DATABASE_URL` in the shell or deployment environment. For PostgreSQL,
use the SQLAlchemy driver form:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

## Commands from repository root

```bash
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
alembic -c alembic.ini history
```

Generate a candidate revision only after reviewing model changes:

```bash
alembic -c alembic.ini revision --autogenerate -m "describe schema change"
```

Inspect every generated revision before applying it, especially constraints,
indexes, data transformations, and downgrade behavior. Back up production
data before a production migration.

The initial revision is a reviewed schema baseline. It has not been applied to
a production database as part of repository setup.
