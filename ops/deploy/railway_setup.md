# Railway Setup (Staging + Production)

## 1) Create projects

Create two Railway projects:

- `pizzeria-staging`
- `pizzeria-prod`

Each project must contain:

- App service built from this repo Dockerfile
- Dedicated PostgreSQL service
- Persistent volume mounted at `/data` for uploaded product images

Set `PRODUCT_IMAGES_DIR=/data/product-images`. Without this volume, images uploaded from the
admin panel would be lost when Railway replaces the application container.

## 2) Variable loading

- Staging: load values from `.env.staging.example`
- Production: load values from `.env.production.example`

Then run:

```bash
./scripts/validate_env.sh staging
./scripts/validate_env.sh production
```

## 3) Deploy command

The Docker image runs the production startup script, which applies migrations and then starts:

```bash
uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
```

No extra start command is required; do not override the Docker CMD unless the replacement also
runs `alembic upgrade head` before Uvicorn.

## 4) Migrations

After each deploy:

```bash
alembic upgrade head
```

Verify:

```bash
alembic current
```

## 5) Smoke checks

```bash
./scripts/smoke_railway.sh https://staging.<your-domain>
./scripts/smoke_railway.sh https://app.<your-domain>
```
