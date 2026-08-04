from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import RESTAURANT_TIMEZONE
from app.database import models

DEFAULTS = {
    "restaurant_name": "Pizzeria",
    "public_phone": "",
    "whatsapp_number": "",
    "address": "",
    "delivery_fee": Decimal("2.50"),
    "minimum_order_amount": Decimal("0"),
    "estimated_delivery_minutes": 35,
    "is_accepting_orders": True,
    "temporary_closed": False,
    "temporary_closed_message": "",
    "banner_text": "",
}


def get_restaurant_day_bounds(target_date: date) -> tuple[datetime, datetime]:
    """Return the restaurant's local day as naive UTC values used by database columns."""
    restaurant_tz = ZoneInfo(RESTAURANT_TIMEZONE)
    start_local = datetime.combine(target_date, time.min, tzinfo=restaurant_tz)
    end_local = start_local + timedelta(days=1)
    start_utc = start_local.astimezone(timezone.utc).replace(tzinfo=None)
    end_utc = end_local.astimezone(timezone.utc).replace(tzinfo=None)
    return start_utc, end_utc


def get_or_create_settings(db: Session) -> models.RestaurantSettings:
    settings = db.get(models.RestaurantSettings, 1)
    if settings is None:
        settings = models.RestaurantSettings(id=1, **DEFAULTS)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def update_settings(db: Session, *, payload: dict) -> models.RestaurantSettings:
    settings = get_or_create_settings(db)
    for key, value in payload.items():
        setattr(settings, key, value)
    db.commit()
    db.refresh(settings)
    return settings


def list_opening_hours(db: Session) -> list[models.OpeningHour]:
    rows = (
        db.query(models.OpeningHour).order_by(models.OpeningHour.day_of_week.asc()).all()
    )
    if rows:
        return rows
    defaults = []
    for day in range(7):
        defaults.append(
            models.OpeningHour(
                day_of_week=day,
                opens_at="10:00",
                closes_at="22:00",
                is_closed=False,
            )
        )
    db.add_all(defaults)
    db.commit()
    return (
        db.query(models.OpeningHour).order_by(models.OpeningHour.day_of_week.asc()).all()
    )


def replace_opening_hours(db: Session, *, payload: list[dict]) -> list[models.OpeningHour]:
    days = [int(row["day_of_week"]) for row in payload]
    if len(days) != 7 or set(days) != set(range(7)):
        raise ValueError("Opening hours must contain each day of the week exactly once")
    db.query(models.OpeningHour).delete()
    db.add_all([models.OpeningHour(**row) for row in payload])
    db.commit()
    return list_opening_hours(db)


def is_restaurant_open(db: Session, *, now: datetime | None = None) -> dict:
    settings = get_or_create_settings(db)
    if settings.temporary_closed:
        return {
            "is_open": False,
            "message": settings.temporary_closed_message or "Temporarily closed",
            "next_opening_time": None,
        }
    if not settings.is_accepting_orders:
        return {
            "is_open": False,
            "message": "Restaurant is not accepting orders",
            "next_opening_time": None,
        }
    current = now or datetime.now(ZoneInfo(RESTAURANT_TIMEZONE))
    if current.tzinfo is not None:
        current = current.astimezone(ZoneInfo(RESTAURANT_TIMEZONE))
    day = current.weekday()
    hm = current.strftime("%H:%M")
    rows = list_opening_hours(db)
    row = next((r for r in rows if r.day_of_week == day), None)
    previous_day = (day - 1) % 7
    previous_row = next((r for r in rows if r.day_of_week == previous_day), None)
    previous_overnight_open = bool(
        previous_row
        and not previous_row.is_closed
        and previous_row.opens_at > previous_row.closes_at
        and hm <= previous_row.closes_at
    )
    current_window_open = bool(
        row
        and not row.is_closed
        and (
            row.opens_at <= hm <= row.closes_at
            if row.opens_at <= row.closes_at
            else hm >= row.opens_at
        )
    )
    if previous_overnight_open or current_window_open:
        return {"is_open": True, "message": "Open now", "next_opening_time": None}
    next_opening = row.opens_at if row and not row.is_closed and hm < row.opens_at else None
    return {"is_open": False, "message": "Closed now", "next_opening_time": next_opening}
