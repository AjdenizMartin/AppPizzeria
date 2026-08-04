#!/usr/bin/env sh
set -eu

if [ "$(id -u)" = "0" ]; then
  case "${PRODUCT_IMAGES_DIR:-}" in
    /data/*)
      mkdir -p "$PRODUCT_IMAGES_DIR"
      chown appuser:appuser "$PRODUCT_IMAGES_DIR"
      ;;
    *)
      echo "[ERROR] PRODUCT_IMAGES_DIR must be located below /data in the container"
      exit 1
      ;;
  esac

  exec gosu appuser "$0" "$@"
fi

echo "[start] validating deployment configuration..."
python scripts/validate_predeploy.py

echo "[start] running Alembic migrations..."
alembic upgrade head

echo "[start] starting API on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
