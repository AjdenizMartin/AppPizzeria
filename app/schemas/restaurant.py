from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_serializer


class RestaurantSettingsPublic(BaseModel):
    restaurant_name: str
    public_phone: str
    whatsapp_number: str
    delivery_fee: Decimal
    minimum_order_amount: Decimal
    estimated_delivery_minutes: int
    is_accepting_orders: bool
    temporary_closed: bool = False
    temporary_closed_message: str | None = None
    banner_text: str | None = None

    @field_serializer("delivery_fee", "minimum_order_amount")
    def serialize_money(self, value: Decimal) -> float:
        return float(value)


class RestaurantSettingsAdminRead(RestaurantSettingsPublic):
    address: str
    updated_at: datetime


class RestaurantSettingsUpdate(BaseModel):
    restaurant_name: str | None = Field(default=None, min_length=1, max_length=200)
    public_phone: str | None = Field(default=None, max_length=50)
    whatsapp_number: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)
    delivery_fee: Decimal | None = Field(default=None, ge=0)
    minimum_order_amount: Decimal | None = Field(default=None, ge=0)
    estimated_delivery_minutes: int | None = Field(default=None, ge=1, le=240)
    is_accepting_orders: bool | None = None
    temporary_closed: bool | None = None
    temporary_closed_message: str | None = Field(default=None, max_length=500)
    banner_text: str | None = Field(default=None, max_length=500)
