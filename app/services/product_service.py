from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import models
from app.services.file_service import delete_product_image, save_product_image


def _validated_product_fields(
    *,
    name: str,
    price: float,
    category: str,
    description: str,
) -> tuple[str, Decimal, str, str]:
    normalized_name = name.strip()
    normalized_category = category.strip()
    normalized_description = description.strip()
    try:
        normalized_price = Decimal(str(price))
    except InvalidOperation:
        raise ValueError("Product price must be a valid number") from None
    if not normalized_price.is_finite() or normalized_price <= 0:
        raise ValueError("Product price must be greater than 0")
    if not normalized_name:
        raise ValueError("Product name is required")
    if not normalized_category:
        raise ValueError("Product category is required")
    if len(normalized_name) > 200 or len(normalized_category) > 100:
        raise ValueError("Product name or category is too long")
    if len(normalized_description) > 1000:
        raise ValueError("Product description is too long")
    return normalized_name, normalized_price, normalized_category, normalized_description


def list_products(db: Session, include_inactive: bool = False) -> list[models.Product]:
    stmt = select(models.Product)
    if not include_inactive:
        stmt = stmt.where(models.Product.is_active.is_(True))
    return list(db.scalars(stmt.order_by(models.Product.id)).all())


async def create_product(
    db: Session,
    name: str,
    price: float,
    category: str,
    description: str = "",
    is_available: bool = True,
    file=None,
) -> models.Product:
    name, normalized_price, category, description = _validated_product_fields(
        name=name,
        price=price,
        category=category,
        description=description,
    )
    image_url = save_product_image(file) if file else None

    product = models.Product(
        name=name,
        price=normalized_price,
        category=category,
        description=description,
        image_url=image_url,
        is_available=is_available,
        is_active=True,
    )

    try:
        db.add(product)
        db.commit()
        db.refresh(product)
    except Exception:
        db.rollback()
        delete_product_image(image_url)
        raise

    return product


async def update_product(
    db: Session,
    product_id: int,
    name: str,
    price: float,
    category: str,
    description: str = "",
    is_available: bool = True,
    is_active: bool = True,
    file=None,
) -> models.Product | None:
    product = db.get(models.Product, product_id)

    if product is None:
        return None

    name, normalized_price, category, description = _validated_product_fields(
        name=name,
        price=price,
        category=category,
        description=description,
    )

    product.name = name
    product.price = normalized_price
    product.category = category
    product.description = description
    product.is_available = is_available
    product.is_active = is_active

    previous_image_url = product.image_url
    new_image_url = save_product_image(file) if file is not None else None
    if new_image_url is not None:
        product.image_url = new_image_url

    try:
        db.commit()
        db.refresh(product)
    except Exception:
        db.rollback()
        delete_product_image(new_image_url)
        raise
    if new_image_url is not None:
        delete_product_image(previous_image_url)

    return product


def delete_product(db: Session, product_id: int) -> bool:
    product = db.get(models.Product, product_id)

    if product is None:
        return False

    has_order_history = (
        db.query(models.OrderItem)
        .filter(models.OrderItem.product_id == product.id)
        .first()
        is not None
    )
    if has_order_history:
        product.is_active = False
        product.is_available = False
        db.commit()
        return True

    image_url = product.image_url
    db.delete(product)
    db.commit()
    delete_product_image(image_url)
    return True


def set_product_archived(db: Session, product_id: int, archived: bool) -> models.Product | None:
    product = db.get(models.Product, product_id)
    if product is None:
        return None
    product.is_active = not archived
    if archived:
        product.is_available = False
    db.commit()
    db.refresh(product)
    return product
