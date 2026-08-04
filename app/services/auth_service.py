from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import APP_ENV
from app.core.security import create_access_token, hash_password, verify_and_update_password
from app.database.models import User
from app.schemas.user import TokenResponse, UserLogin, UserProfileUpdate, UserRead, UserRegister


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    normalized_email = normalize_email(email)
    return db.scalar(select(User).where(User.email == normalized_email))


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def _first_user_should_be_admin(db: Session) -> bool:
    if APP_ENV in {"staging", "production"}:
        return False
    user_count = db.scalar(select(func.count()).select_from(User)) or 0
    return user_count == 0


def register_user(db: Session, payload: UserRegister) -> User:
    email = normalize_email(payload.email)

    if get_user_by_email(db, email) is not None:
        raise ValueError("A user with that email already exists")

    is_admin = _first_user_should_be_admin(db)

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        is_admin=is_admin,
        role="owner" if is_admin else "customer",
        full_name=payload.full_name.strip() or None,
        address_line=payload.address_line.strip() or None,
        city=payload.city.strip() or None,
        postal_code=payload.postal_code.strip() or None,
        phone=payload.phone.strip() or None,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise ValueError("A user with that email already exists") from None

    return user


def authenticate_user(db: Session, payload: UserLogin) -> User | None:
    user = get_user_by_email(db, payload.email)

    if user is None:
        return None

    verified, updated_hash = verify_and_update_password(payload.password, user.hashed_password)
    if not verified:
        return None
    if updated_hash:
        user.hashed_password = updated_hash
        db.commit()

    return user


def build_token_response(user: User) -> TokenResponse:
    role = _normalize_role(user)
    if user.role != role:
        user.role = role
    access_token = create_access_token(
        subject=str(user.id),
        email=user.email,
        is_admin=user.is_admin,
        role=role,
    )
    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user),
    )


def update_user_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, field, value.strip() or None)
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id.asc())).all())


def update_user_role(db: Session, user_id: int, role: str) -> User | None:
    user = db.get(User, user_id)
    if user is None:
        return None
    normalized = role.strip().lower()
    if user.role == "owner" and normalized != "owner":
        owner_count = db.scalar(
            select(func.count()).select_from(User).where(User.role == "owner")
        ) or 0
        if owner_count <= 1:
            raise ValueError("The last owner cannot be demoted")
    user.role = normalized
    user.is_admin = normalized in {"owner", "manager", "staff"}
    db.commit()
    db.refresh(user)
    return user
def _normalize_role(user: User) -> str:
    role = (user.role or "").strip().lower()
    if role in {"owner", "manager", "staff", "customer"}:
        return role
    return "owner" if user.is_admin else "customer"
