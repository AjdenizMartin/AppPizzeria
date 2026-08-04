import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
STATIC_DIR = BASE_DIR / "app" / "static"
_product_images_dir = (os.getenv("PRODUCT_IMAGES_DIR") or "").strip()
PRODUCT_IMAGES_DIR_CONFIGURED = bool(_product_images_dir)
PRODUCT_IMAGES_DIR = (
    Path(_product_images_dir).expanduser().resolve()
    if _product_images_dir
    else STATIC_DIR / "images"
)

_frontend_dist_dir = BASE_DIR / "frontend-react" / "dist"
FRONTEND_DIR = (
    Path(os.getenv("FRONTEND_DIR")).resolve()
    if os.getenv("FRONTEND_DIR")
    else _frontend_dist_dir
)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./pizzeria.db").strip()
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://127.0.0.1:5173").rstrip("/")
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
MANAGED_DEPLOYMENT = bool(
    (os.getenv("RAILWAY_ENVIRONMENT") or "").strip()
    or (os.getenv("RAILWAY_PROJECT_ID") or "").strip()
)
RESTAURANT_TIMEZONE = os.getenv("RESTAURANT_TIMEZONE", "Europe/Dublin").strip()
AUTO_CREATE_TABLES = os.getenv("AUTO_CREATE_TABLES", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me").strip()
TOKEN_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
STRIPE_KEY = (os.getenv("STRIPE_KEY") or "").strip()
STRIPE_WEBHOOK_SECRET = (os.getenv("STRIPE_WEBHOOK_SECRET") or "").strip()
PRINT_AGENT_KEY = (os.getenv("PRINT_AGENT_KEY") or "").strip()
PRINT_JOB_MAX_ATTEMPTS = int(os.getenv("PRINT_JOB_MAX_ATTEMPTS", "3"))
PRINT_JOB_LOCK_TIMEOUT_SECONDS = int(os.getenv("PRINT_JOB_LOCK_TIMEOUT_SECONDS", "120"))
PRINT_FAILURE_ALERT_THRESHOLD = int(os.getenv("PRINT_FAILURE_ALERT_THRESHOLD", "3"))
ERROR_RATE_ALERT_THRESHOLD = float(os.getenv("ERROR_RATE_ALERT_THRESHOLD", "5.0"))
CRITICAL_EVENTS_HISTORY_LIMIT = int(os.getenv("CRITICAL_EVENTS_HISTORY_LIMIT", "100"))
MAX_PRODUCT_IMAGE_MB = int(os.getenv("MAX_PRODUCT_IMAGE_MB", "3"))
ALLOWED_PRODUCT_IMAGE_TYPES = {
    value.strip().lower()
    for value in os.getenv(
        "ALLOWED_PRODUCT_IMAGE_TYPES",
        "image/jpeg,image/png,image/webp",
    ).split(",")
    if value.strip()
}
SMTP_HOST = (os.getenv("SMTP_HOST") or "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = (os.getenv("SMTP_USER") or "").strip()
SMTP_PASSWORD = (os.getenv("SMTP_PASSWORD") or "").strip()
SMTP_FROM_EMAIL = (os.getenv("SMTP_FROM_EMAIL") or SMTP_USER or "no-reply@pizzeria.local").strip()
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}
ADMIN_EMAILS = {
    email.strip().lower()
    for email in os.getenv("ADMIN_EMAILS", "").split(",")
    if email.strip()
}

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", FRONTEND_BASE_URL).split(",")
    if origin.strip()
]
if not CORS_ORIGINS:
    CORS_ORIGINS = [FRONTEND_BASE_URL]

DEFAULT_SECRET_KEY = "dev-secret-key-change-me"

try:
    ZoneInfo(RESTAURANT_TIMEZONE)
except ZoneInfoNotFoundError as exc:
    raise RuntimeError(f"Invalid RESTAURANT_TIMEZONE: {RESTAURANT_TIMEZONE}") from exc


def validate_deployment_config() -> None:
    if MANAGED_DEPLOYMENT and APP_ENV not in {"staging", "production"}:
        raise RuntimeError(
            "Unsafe managed deployment: APP_ENV must be 'staging' or 'production'"
        )
    if APP_ENV not in {"staging", "production"}:
        return

    errors: list[str] = []
    if AUTO_CREATE_TABLES:
        errors.append(f"AUTO_CREATE_TABLES must be false in {APP_ENV}")
    if not SECRET_KEY or SECRET_KEY == DEFAULT_SECRET_KEY or len(SECRET_KEY) < 32:
        errors.append("SECRET_KEY must be a non-default value of at least 32 characters")
    if APP_ENV == "production" and not STRIPE_KEY.startswith("sk_live_"):
        errors.append("STRIPE_KEY must be a live secret key in production")
    if APP_ENV == "staging" and not STRIPE_KEY.startswith("sk_test_"):
        errors.append("STRIPE_KEY must be a test secret key in staging")
    if not STRIPE_WEBHOOK_SECRET.startswith("whsec_"):
        errors.append(f"STRIPE_WEBHOOK_SECRET must be configured in {APP_ENV}")
    if len(PRINT_AGENT_KEY) < 32:
        errors.append("PRINT_AGENT_KEY must contain at least 32 characters")
    if not DATABASE_URL.startswith(("postgresql://", "postgres://")):
        errors.append(f"DATABASE_URL must use PostgreSQL in {APP_ENV}")
    if not FRONTEND_BASE_URL.startswith("https://"):
        errors.append(f"FRONTEND_BASE_URL must use HTTPS in {APP_ENV}")
    if not CORS_ORIGINS or any(
        origin == "*" or not origin.startswith("https://") for origin in CORS_ORIGINS
    ):
        errors.append(f"CORS_ORIGINS must contain only explicit HTTPS origins in {APP_ENV}")
    if not ADMIN_EMAILS:
        errors.append("ADMIN_EMAILS must contain at least one administrator")
    smtp_credentials = [SMTP_HOST, SMTP_USER, SMTP_PASSWORD]
    smtp_enabled = any(smtp_credentials)
    if smtp_enabled and not all([*smtp_credentials, SMTP_FROM_EMAIL]):
        errors.append(f"SMTP must be fully configured in {APP_ENV}")
    if smtp_enabled and not SMTP_USE_TLS:
        errors.append(f"SMTP_USE_TLS must be enabled in {APP_ENV}")
    if not PRODUCT_IMAGES_DIR_CONFIGURED:
        errors.append(
            "PRODUCT_IMAGES_DIR must point to a persistent mounted volume in deployed environments"
        )

    if errors:
        raise RuntimeError(f"Unsafe {APP_ENV} configuration: " + "; ".join(errors))


def validate_production_config() -> None:
    """Backward-compatible entry point for deployment configuration validation."""
    validate_deployment_config()
