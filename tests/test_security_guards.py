import app.main as main_module
from app.core import config as config_module


def _set_valid_production_config(monkeypatch) -> None:
    monkeypatch.setattr(config_module, "APP_ENV", "production")
    monkeypatch.setattr(config_module, "AUTO_CREATE_TABLES", False)
    monkeypatch.setattr(config_module, "SECRET_KEY", "s" * 32)
    monkeypatch.setattr(config_module, "STRIPE_KEY", "sk_live_valid")
    monkeypatch.setattr(config_module, "STRIPE_WEBHOOK_SECRET", "whsec_valid")
    monkeypatch.setattr(config_module, "PRINT_AGENT_KEY", "p" * 32)
    monkeypatch.setattr(config_module, "DATABASE_URL", "postgresql://user:pass@host/db")
    monkeypatch.setattr(config_module, "FRONTEND_BASE_URL", "https://app.example.com")
    monkeypatch.setattr(config_module, "CORS_ORIGINS", ["https://app.example.com"])
    monkeypatch.setattr(config_module, "ADMIN_EMAILS", {"owner@example.com"})
    monkeypatch.setattr(config_module, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(config_module, "SMTP_USER", "owner@example.com")
    monkeypatch.setattr(config_module, "SMTP_PASSWORD", "smtp-password")
    monkeypatch.setattr(config_module, "SMTP_FROM_EMAIL", "orders@example.com")
    monkeypatch.setattr(config_module, "SMTP_USE_TLS", True)
    monkeypatch.setattr(config_module, "PRODUCT_IMAGES_DIR_CONFIGURED", True)


def _set_valid_staging_config(monkeypatch) -> None:
    _set_valid_production_config(monkeypatch)
    monkeypatch.setattr(config_module, "APP_ENV", "staging")
    monkeypatch.setattr(config_module, "STRIPE_KEY", "sk_test_valid")


def test_production_rejects_auto_create_tables(monkeypatch):
    monkeypatch.setattr(main_module, "APP_ENV", "production")
    monkeypatch.setattr(main_module, "AUTO_CREATE_TABLES", True)

    try:
        main_module._validate_startup_configuration()
    except RuntimeError as exc:
        assert "AUTO_CREATE_TABLES" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for insecure production startup config")


def test_production_rejects_default_secret_key(monkeypatch):
    monkeypatch.setattr(config_module, "APP_ENV", "production")
    monkeypatch.setattr(config_module, "AUTO_CREATE_TABLES", False)
    monkeypatch.setattr(config_module, "SECRET_KEY", "dev-secret-key-change-me")
    monkeypatch.setattr(config_module, "STRIPE_KEY", "sk_live_x")
    monkeypatch.setattr(config_module, "STRIPE_WEBHOOK_SECRET", "whsec_x")
    monkeypatch.setattr(config_module, "PRINT_AGENT_KEY", "print_x")
    monkeypatch.setattr(config_module, "DATABASE_URL", "postgresql://user:pass@host/db")
    monkeypatch.setattr(config_module, "FRONTEND_BASE_URL", "https://app.example.com")
    monkeypatch.setattr(config_module, "CORS_ORIGINS", ["https://app.example.com"])

    try:
        config_module.validate_production_config()
    except RuntimeError as exc:
        assert "SECRET_KEY" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for default SECRET_KEY in production")


def test_production_requires_stripe_webhook_secret(monkeypatch):
    monkeypatch.setattr(config_module, "APP_ENV", "production")
    monkeypatch.setattr(config_module, "AUTO_CREATE_TABLES", False)
    monkeypatch.setattr(config_module, "SECRET_KEY", "real-secret")
    monkeypatch.setattr(config_module, "STRIPE_KEY", "sk_live_x")
    monkeypatch.setattr(config_module, "STRIPE_WEBHOOK_SECRET", "")
    monkeypatch.setattr(config_module, "PRINT_AGENT_KEY", "print_x")
    monkeypatch.setattr(config_module, "DATABASE_URL", "postgresql://user:pass@host/db")
    monkeypatch.setattr(config_module, "FRONTEND_BASE_URL", "https://app.example.com")
    monkeypatch.setattr(config_module, "CORS_ORIGINS", ["https://app.example.com"])

    try:
        config_module.validate_production_config()
    except RuntimeError as exc:
        assert "STRIPE_WEBHOOK_SECRET" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for missing STRIPE_WEBHOOK_SECRET")


def test_valid_production_configuration_is_accepted(monkeypatch):
    _set_valid_production_config(monkeypatch)

    config_module.validate_production_config()


def test_production_accepts_email_notifications_disabled(monkeypatch):
    _set_valid_production_config(monkeypatch)
    monkeypatch.setattr(config_module, "SMTP_HOST", "")
    monkeypatch.setattr(config_module, "SMTP_USER", "")
    monkeypatch.setattr(config_module, "SMTP_PASSWORD", "")
    monkeypatch.setattr(config_module, "SMTP_FROM_EMAIL", "no-reply@pizzeria.local")

    config_module.validate_production_config()


def test_production_requires_https_strong_print_key_admin_and_smtp(monkeypatch):
    _set_valid_production_config(monkeypatch)
    monkeypatch.setattr(config_module, "FRONTEND_BASE_URL", "http://app.example.com")
    monkeypatch.setattr(config_module, "CORS_ORIGINS", ["http://app.example.com"])
    monkeypatch.setattr(config_module, "PRINT_AGENT_KEY", "weak")
    monkeypatch.setattr(config_module, "ADMIN_EMAILS", set())
    monkeypatch.setattr(config_module, "SMTP_PASSWORD", "")

    try:
        config_module.validate_production_config()
    except RuntimeError as exc:
        message = str(exc)
        assert "HTTPS" in message
        assert "PRINT_AGENT_KEY" in message
        assert "ADMIN_EMAILS" in message
        assert "SMTP" in message
    else:
        raise AssertionError("Expected RuntimeError for incomplete production config")


def test_valid_staging_configuration_is_accepted(monkeypatch):
    _set_valid_staging_config(monkeypatch)

    config_module.validate_deployment_config()


def test_staging_rejects_live_stripe_key(monkeypatch):
    _set_valid_staging_config(monkeypatch)
    monkeypatch.setattr(config_module, "STRIPE_KEY", "sk_live_wrong_environment")

    try:
        config_module.validate_deployment_config()
    except RuntimeError as exc:
        assert "test secret key" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for a live Stripe key in staging")


def test_managed_deployment_rejects_implicit_development_mode(monkeypatch):
    monkeypatch.setattr(config_module, "MANAGED_DEPLOYMENT", True)
    monkeypatch.setattr(config_module, "APP_ENV", "development")

    try:
        config_module.validate_deployment_config()
    except RuntimeError as exc:
        assert "APP_ENV" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for implicit managed deployment mode")
