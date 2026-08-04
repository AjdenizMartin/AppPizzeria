#!/usr/bin/env bash

set -euo pipefail

MODE="${1:-production}"

if [[ "$MODE" != "production" && "$MODE" != "staging" ]]; then
  echo "Usage: $0 [staging|production]"
  exit 1
fi

missing=0

required_vars=(
  APP_ENV
  DATABASE_URL
  AUTO_CREATE_TABLES
  RESTAURANT_TIMEZONE
  SECRET_KEY
  ACCESS_TOKEN_EXPIRE_MINUTES
  FRONTEND_BASE_URL
  CORS_ORIGINS
  ADMIN_EMAILS
  PRINT_AGENT_KEY
  PRINT_JOB_MAX_ATTEMPTS
  PRINT_JOB_LOCK_TIMEOUT_SECONDS
  STRIPE_KEY
  STRIPE_WEBHOOK_SECRET
  SMTP_HOST
  SMTP_PORT
  SMTP_USER
  SMTP_PASSWORD
  SMTP_FROM_EMAIL
  SMTP_USE_TLS
  PRODUCT_IMAGES_DIR
)

for var in "${required_vars[@]}"; do
  if [[ -z "${!var:-}" ]]; then
    echo "[FAIL] Missing: $var"
    missing=1
  else
    echo "[OK] $var"
  fi
done

if [[ "${AUTO_CREATE_TABLES:-}" != "false" ]]; then
  echo "[FAIL] AUTO_CREATE_TABLES must be 'false' in $MODE"
  missing=1
fi

if [[ "${APP_ENV:-}" != "$MODE" ]]; then
  echo "[FAIL] APP_ENV must be '$MODE'"
  missing=1
fi

if [[ "${DATABASE_URL:-}" != postgresql://* && "${DATABASE_URL:-}" != postgres://* ]]; then
  echo "[FAIL] DATABASE_URL must use PostgreSQL"
  missing=1
fi

if [[ "${FRONTEND_BASE_URL:-}" != https://* ]]; then
  echo "[FAIL] FRONTEND_BASE_URL must use HTTPS"
  missing=1
fi

if [[ "${CORS_ORIGINS:-}" == *"*"* || "${CORS_ORIGINS:-}" == *"http://"* ]]; then
  echo "[FAIL] CORS_ORIGINS must contain only explicit HTTPS origins"
  missing=1
fi

if [[ ! "${SECRET_KEY:-}" =~ ^.{32,}$ ]]; then
  echo "[FAIL] SECRET_KEY must contain at least 32 characters"
  missing=1
fi

if [[ ! "${PRINT_AGENT_KEY:-}" =~ ^.{32,}$ ]]; then
  echo "[FAIL] PRINT_AGENT_KEY must contain at least 32 characters"
  missing=1
fi

if [[ "${PRODUCT_IMAGES_DIR:-}" != /* ]]; then
  echo "[FAIL] PRODUCT_IMAGES_DIR must be an absolute persistent volume path"
  missing=1
fi

if [[ "${STRIPE_WEBHOOK_SECRET:-}" != whsec_* ]]; then
  echo "[FAIL] STRIPE_WEBHOOK_SECRET must start with whsec_"
  missing=1
fi

if [[ "${SMTP_USE_TLS:-}" != "true" ]]; then
  echo "[FAIL] SMTP_USE_TLS must be 'true'"
  missing=1
fi

if [[ "$MODE" == "production" ]]; then
  if [[ "${STRIPE_KEY:-}" != sk_live_* ]]; then
    echo "[FAIL] STRIPE_KEY must be a live key (sk_live_*)"
    missing=1
  fi
fi

if [[ "$MODE" == "staging" ]]; then
  if [[ "${STRIPE_KEY:-}" != sk_test_* ]]; then
    echo "[FAIL] STRIPE_KEY must be a test key (sk_test_*)"
    missing=1
  fi
fi

if [[ "$missing" -ne 0 ]]; then
  printf "\nEnvironment validation failed.\n"
  exit 1
fi

printf "\nEnvironment validation passed for %s.\n" "$MODE"
