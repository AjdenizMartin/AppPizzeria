from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_serializer

OrderStatusInput = Literal[
    "created",
    "paid",
    "accepted",
    "printing",
    "printed",
    "ready",
    "delivered",
    "failed",
    "cancelled",
]

PrintJobStatusInput = Literal["pending", "printing", "printed", "failed"]


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=99)
    extras: str = Field(default="", max_length=500)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1, max_length=100)
    customer_name: str = Field(min_length=1, max_length=200)
    customer_email: EmailStr
    customer_phone: str = Field(min_length=6, max_length=30)
    fulfillment_method: Literal["delivery", "collection"] = "delivery"
    delivery_address: str = Field(default="", max_length=500)
    delivery_city: str = Field(default="", max_length=100)
    delivery_postal_code: str = Field(default="", max_length=20)
    delivery_notes: str = Field(default="", max_length=1000)
    payment_method: Literal["card", "cash"] = "card"


class OrderCreateResponse(BaseModel):
    order_id: int
    total: float
    status: str


class CashCheckoutResponse(BaseModel):
    order_id: int
    total: float
    status: str
    payment_method: str


class OrderStatusUpdate(BaseModel):
    status: OrderStatusInput


class OrderTrackingRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=6, max_length=30)


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    quantity: int
    price: Decimal
    extras: str | None = None

    @field_serializer("price")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class PrintJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: PrintJobStatusInput
    attempt_count: int
    max_attempts: int
    last_error: str | None = None
    locked_by: str | None = None
    created_at: datetime
    updated_at: datetime
    printed_at: datetime | None = None


class OrderStatusEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    old_status: str | None = None
    new_status: str
    changed_by_user_id: int | None = None
    source: str
    note: str | None = None
    created_at: datetime


class OrderStatusTimelineEventRead(BaseModel):
    status: str
    label: str
    created_at: datetime


class OrderAdminRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    customer_name: str
    customer_email: str | None = None
    customer_phone: str
    delivery_address: str
    delivery_city: str
    delivery_postal_code: str
    delivery_notes: str | None = None
    fulfillment_method: str
    payment_method: str
    delivery_fee: Decimal
    total_price: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]
    print_jobs: list[PrintJobRead]
    status_events: list[OrderStatusEventRead] = Field(default_factory=list)

    @field_serializer("delivery_fee", "total_price")
    def serialize_money(self, value: Decimal) -> float:
        return float(value)


class OrderTrackingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    customer_name: str
    customer_email: str | None = None
    customer_phone: str
    delivery_address: str
    delivery_city: str
    delivery_postal_code: str
    delivery_notes: str | None = None
    fulfillment_method: str
    payment_method: str
    delivery_fee: Decimal
    total_price: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]
    print_jobs: list[PrintJobRead]
    status_events: list[OrderStatusTimelineEventRead] = Field(default_factory=list)

    @field_serializer("delivery_fee", "total_price")
    def serialize_money(self, value: Decimal) -> float:
        return float(value)


class PrintRequeueResponse(BaseModel):
    order_id: int
    print_job: PrintJobRead
