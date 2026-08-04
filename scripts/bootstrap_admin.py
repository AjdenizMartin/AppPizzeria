import os
import sys

from email_validator import EmailNotValidError, validate_email

from app.core.config import ADMIN_EMAILS
from app.core.security import hash_password
from app.database import models
from app.database.database import SessionLocal


def main() -> int:
    email_raw = (os.getenv("BOOTSTRAP_ADMIN_EMAIL") or "").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD") or ""

    if not email_raw or not password:
        print("BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are required")
        return 1
    try:
        email = validate_email(email_raw, check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        print("BOOTSTRAP_ADMIN_EMAIL is not a valid email address")
        return 1
    if email not in ADMIN_EMAILS:
        print("BOOTSTRAP_ADMIN_EMAIL must be included in ADMIN_EMAILS")
        return 1
    if len(password) < 12 or len(password) > 128:
        print("BOOTSTRAP_ADMIN_PASSWORD must contain between 12 and 128 characters")
        return 1

    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.email == email).one_or_none()
        if user is None:
            user = models.User(email=email, hashed_password="", role="owner", is_admin=True)
            db.add(user)
        user.hashed_password = hash_password(password)
        user.role = "owner"
        user.is_admin = True
        db.commit()
        print(f"Owner account ready: {email}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
