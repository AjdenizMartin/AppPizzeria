import os
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_SECRET_KEY = "dev-secret-key-change-me"


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _is_localhost(value: str) -> bool:
    normalized = value.strip().lower()
    return "127.0.0.1" in normalized or "localhost" in normalized


def main() -> int:
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    auto_create_tables = _as_bool(os.getenv("AUTO_CREATE_TABLES", "true"))
    database_url = (os.getenv("DATABASE_URL") or "").strip()
    frontend_base_url = (os.getenv("FRONTEND_BASE_URL") or "").strip()
    cors_origins_raw = (os.getenv("CORS_ORIGINS") or "").strip()
    secret_key = (os.getenv("SECRET_KEY") or "").strip()
    stripe_key = (os.getenv("STRIPE_KEY") or "").strip()
    stripe_webhook_secret = (os.getenv("STRIPE_WEBHOOK_SECRET") or "").strip()
    print_agent_key = (os.getenv("PRINT_AGENT_KEY") or "").strip()
    smtp_host = (os.getenv("SMTP_HOST") or "").strip()
    smtp_user = (os.getenv("SMTP_USER") or "").strip()
    smtp_password = (os.getenv("SMTP_PASSWORD") or "").strip()
    smtp_from = (os.getenv("SMTP_FROM_EMAIL") or "").strip()
    smtp_use_tls = _as_bool(os.getenv("SMTP_USE_TLS", "true"))
    product_images_dir = (os.getenv("PRODUCT_IMAGES_DIR") or "").strip()
    restaurant_timezone = (os.getenv("RESTAURANT_TIMEZONE") or "Europe/Dublin").strip()

    errors: list[str] = []

    if app_env not in {"staging", "production"}:
        errors.append("APP_ENV must be 'staging' or 'production' for predeploy validation")

    if not database_url.startswith(("postgresql://", "postgres://")):
        errors.append("DATABASE_URL must use PostgreSQL in production")

    if auto_create_tables:
        errors.append("AUTO_CREATE_TABLES must be false in production")

    if not frontend_base_url.startswith("https://"):
        errors.append("FRONTEND_BASE_URL must use HTTPS")

    if not cors_origins_raw:
        errors.append("CORS_ORIGINS is required in production")
    else:
        origins = [origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()]
        if any(origin == "*" for origin in origins):
            errors.append("CORS_ORIGINS must not contain wildcard '*' in production")
        if any(_is_localhost(origin) for origin in origins):
            errors.append("CORS_ORIGINS must not include localhost/127.0.0.1 in production")
        if any(not origin.startswith("https://") for origin in origins):
            errors.append("CORS_ORIGINS must contain only HTTPS origins in production")

    if not secret_key or secret_key == DEFAULT_SECRET_KEY or len(secret_key) < 32:
        errors.append("SECRET_KEY must be a non-default value of at least 32 characters")

    if app_env == "production" and not stripe_key.startswith("sk_live_"):
        errors.append("STRIPE_KEY must be a live secret key in production")
    if app_env == "staging" and not stripe_key.startswith("sk_test_"):
        errors.append("STRIPE_KEY must be a test secret key in staging")

    if not stripe_webhook_secret.startswith("whsec_"):
        errors.append("STRIPE_WEBHOOK_SECRET must start with whsec_")

    if len(print_agent_key) < 32:
        errors.append("PRINT_AGENT_KEY must contain at least 32 characters")

    if not (os.getenv("ADMIN_EMAILS") or "").strip():
        errors.append("ADMIN_EMAILS must contain at least one administrator")

    smtp_values = [smtp_host, smtp_user, smtp_password, smtp_from]
    smtp_enabled = any(smtp_values)
    if smtp_enabled and not all(smtp_values):
        errors.append(
            "SMTP must be fully configured with SMTP_HOST, SMTP_USER, "
            "SMTP_PASSWORD and SMTP_FROM_EMAIL"
        )
    if smtp_enabled and not smtp_use_tls:
        errors.append("SMTP_USE_TLS must be true in production")

    if not product_images_dir.startswith("/"):
        errors.append("PRODUCT_IMAGES_DIR must be an absolute persistent volume path")

    try:
        ZoneInfo(restaurant_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        errors.append("RESTAURANT_TIMEZONE must be a valid IANA timezone")

    if errors:
        for error in errors:
            print(f"[ERROR] {error}")
        return 1

    print("[OK] pre-deploy configuration validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
