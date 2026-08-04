# Required Environment Variables (Staging + Production)

Use different values per environment.

## Core

- `APP_ENV` (`staging` or `production`)
- `DATABASE_URL` (PostgreSQL)
- `AUTO_CREATE_TABLES=false`
- `SECRET_KEY` (high entropy)
- `ACCESS_TOKEN_EXPIRE_MINUTES`

## Frontend + CORS

- `FRONTEND_BASE_URL`
- `CORS_ORIGINS`

## Admin and operations

- `ADMIN_EMAILS`
- `PRINT_AGENT_KEY`
- `PRINT_JOB_MAX_ATTEMPTS`
- `PRINT_JOB_LOCK_TIMEOUT_SECONDS`
- `PRODUCT_IMAGES_DIR` (persistent mounted volume, recommended: `/data/product-images`)

`BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` are temporary values used only by
`scripts/bootstrap_admin.py`; never keep the password configured after initial provisioning.

## Stripe

- `STRIPE_KEY`
- `STRIPE_WEBHOOK_SECRET`

## SMTP

Optional. Leave the SMTP credential variables empty to disable customer email notifications.
If any SMTP credential is configured, all the following values are required:

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`
- `SMTP_USE_TLS`

## Observability thresholds

- `PRINT_FAILURE_ALERT_THRESHOLD`
- `ERROR_RATE_ALERT_THRESHOLD`
- `CRITICAL_EVENTS_HISTORY_LIMIT`
