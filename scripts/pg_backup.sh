#!/usr/bin/env bash

set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is required"
  exit 1
fi

if ! command -v pg_dump >/dev/null 2>&1 || ! command -v pg_restore >/dev/null 2>&1; then
  echo "PostgreSQL client tools (pg_dump and pg_restore) are required"
  exit 1
fi

TS="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${1:-./backups}"
mkdir -p "$OUT_DIR"
OUT_FILE="$OUT_DIR/pizzeria_${TS}.dump"
TMP_FILE="${OUT_FILE}.tmp"

cleanup() {
  rm -f "$TMP_FILE"
}
trap cleanup EXIT

echo "Creating backup: $OUT_FILE"
pg_dump --format=custom --no-owner --no-privileges --dbname="$DATABASE_URL" --file="$TMP_FILE"
pg_restore --list "$TMP_FILE" >/dev/null
mv "$TMP_FILE" "$OUT_FILE"

echo "Backup completed: $OUT_FILE"
