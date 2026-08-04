# Release validation evidence

Validated on 2026-07-05 against the current worktree.

## Automated gates

- `pytest -q`: 143 tests passed.
- `ruff check app tests print_agent scripts migrations`: passed.
- `git diff --check`: passed.
- `npm run lint`: passed.
- `npm run build`: passed with Vite 6.4.3.
- `pip-audit --local`: no known vulnerabilities in third-party Python packages.
- `npm audit --omit=dev` and `npm audit`: 0 vulnerabilities.
- `alembic heads`, `alembic current`, and `alembic check`: one head,
  `b3c4d5e6f7a8`, with no pending model operations.

## Production-equivalent validation

- Built `pizzeria-app:delivery-final` successfully from the Dockerfile.
- Started the image as UID/GID `10001` against a clean PostgreSQL 16 database.
- The startup command validated configuration before applying all migrations.
- An intentionally incomplete production configuration exited with status 1 before startup.
- `/health` returned HTTP 200 with CSP, HSTS, frame, referrer and MIME protections.
- The compiled React SPA, public catalog, basket and checkout rendered without browser errors.
- Owner dashboard rendered settings, users, reports, catalog and operational metrics.
- Staff dashboard rendered only orders and permitted operational information.
- Owner bootstrap command created the initial owner inside the final image.
- A product image uploaded through the admin API remained available after replacing the app
  container while reusing the persistent `/data` volume.
- PostgreSQL backup was created with `scripts/pg_backup.sh`; after deleting all fictitious products
  and users, `scripts/pg_restore.sh` recovered the product, owner, staff user and Alembic head.

## Deliberately external checks

The real Stripe account, SMTP sender, domain/TLS, Railway services and restaurant Windows printer
cannot be validated from this workstation. Their exact acceptance steps are listed in
`ops/deploy/client_go_live_checklist.md`. Physical printer coexistence remains the only hardware
test; automated tests already cover ticket rendering, Windows PowerShell queue invocation, retries,
stale lock recovery, failure and reprint behavior.
