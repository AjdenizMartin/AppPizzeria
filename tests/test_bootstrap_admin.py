from app.core.security import hash_password, verify_password
from app.database import models
from scripts import bootstrap_admin


def test_bootstrap_admin_creates_owner(db_session, monkeypatch):
    monkeypatch.setattr(bootstrap_admin, "ADMIN_EMAILS", {"owner@example.com"})
    monkeypatch.setattr(bootstrap_admin, "SessionLocal", lambda: db_session)
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "owner@example.com")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "strong-owner-password")

    assert bootstrap_admin.main() == 0

    user = db_session.query(models.User).filter_by(email="owner@example.com").one()
    assert user.role == "owner"
    assert user.is_admin is True
    assert verify_password("strong-owner-password", user.hashed_password)


def test_bootstrap_admin_reclaims_existing_customer_account(db_session, monkeypatch):
    user = models.User(
        email="owner@example.com",
        hashed_password=hash_password("attacker-password"),
        role="customer",
        is_admin=False,
    )
    db_session.add(user)
    db_session.commit()

    monkeypatch.setattr(bootstrap_admin, "ADMIN_EMAILS", {"owner@example.com"})
    monkeypatch.setattr(bootstrap_admin, "SessionLocal", lambda: db_session)
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "owner@example.com")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "replacement-password")

    assert bootstrap_admin.main() == 0

    updated = db_session.query(models.User).filter_by(email="owner@example.com").one()
    assert updated.role == "owner"
    assert updated.is_admin is True
    assert verify_password("replacement-password", updated.hashed_password)
