#!/usr/bin/env bash

set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is required"
  exit 1
fi

if ! command -v pg_restore >/dev/null 2>&1; then
  echo "PostgreSQL client tool pg_restore is required"
  exit 1
fi

DUMP_FILE="${1:-}"

if [[ -z "$DUMP_FILE" ]]; then
  echo "Usage: $0 <path-to-backup.dump>"
  exit 1
fi

if [[ ! -f "$DUMP_FILE" ]]; then
  echo "Dump file not found: $DUMP_FILE"
  exit 1
fi

echo "Restoring backup from: $DUMP_FILE"
pg_restore --list "$DUMP_FILE" >/dev/null
pg_restore \
  --clean \
  --if-exists \
  --exit-on-error \
  --no-owner \
  --no-privileges \
  --dbname="$DATABASE_URL" \
  "$DUMP_FILE"

echo "Restore completed."
