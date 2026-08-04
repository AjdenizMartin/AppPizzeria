import json
import logging
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urljoin

import stripe
from sqlalchemy.orm import Session

from app.core.config import APP_ENV, FRONTEND_BASE_URL, STRIPE_KEY, STRIPE_WEBHOOK_SECRET
from app.services.printing_service import get_order_with_details

logger = logging.getLogger(__name__)
CENT = Decimal("0.01")


class StripeConfigurationError(RuntimeError):
    """Raised when Stripe cannot be used because server configuration is incomplete."""


def _to_cents(value: Decimal | int | float) -> int:
    amount = Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
    return int(amount * 100)


def _configure_stripe() -> None:
    if not STRIPE_KEY:
        raise StripeConfigurationError("Stripe API key is not configured")

    if not STRIPE_KEY.startswith("sk_"):
        raise StripeConfigurationError("Stripe API key has an invalid format")

    stripe.api_key = STRIPE_KEY


def create_checkout_for_order(db: Session, *, order_id: int) -> str:
    _configure_stripe()

    order = get_order_with_details(db, order_id)
    if order is None:
        raise LookupError("Order not found")
    if not order.items:
        raise ValueError("Order has no items")
    if (order.payment_method or "").lower() != "card":
        raise ValueError("Only card orders can start Stripe checkout")

    status = (order.status or "created").lower()
    if status == "cancelled":
        raise ValueError("Cancelled orders cannot start card checkout")
    if status in {"paid", "accepted", "printing", "printed", "ready", "delivered"}:
        raise ValueError(f"Order is already in status '{status}'")
    order_total = Decimal(str(order.total_price or 0)).quantize(CENT, rounding=ROUND_HALF_UP)
    if order_total <= 0:
        raise ValueError("Order total must be greater than 0")

    line_items = []
    calculated_total = Decimal("0")

    for item in order.items:
        item_price = Decimal(str(item.price)).quantize(CENT, rounding=ROUND_HALF_UP)
        unit_amount = _to_cents(item_price)
        if unit_amount <= 0:
            raise ValueError("Order item price must be greater than 0")
        calculated_total += item_price * item.quantity
        line_items.append({
            "price_data": {
                "currency": "eur",
                "product_data": {
                    "name": item.product_name,
                },
                "unit_amount": unit_amount,
            },
            "quantity": item.quantity,
        })

    delivery_fee = Decimal(str(order.delivery_fee or 0)).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )
    if delivery_fee > 0:
        calculated_total += delivery_fee
        line_items.append({
            "price_data": {
                "currency": "eur",
                "product_data": {"name": "Delivery fee"},
                "unit_amount": _to_cents(delivery_fee),
            },
            "quantity": 1,
        })

    if calculated_total.quantize(CENT, rounding=ROUND_HALF_UP) != order_total:
        raise ValueError("Order total does not match stored order items")

    cancel_url = urljoin(f"{FRONTEND_BASE_URL}/", "checkout")
    success_url = urljoin(
        f"{FRONTEND_BASE_URL}/",
        f"order-confirmation/{order_id}?method=card",
    )

    session_payload: dict = {
        "payment_method_types": ["card"],
        "line_items": line_items,
        "mode": "payment",
        "client_reference_id": str(order_id),
        "customer_email": order.customer_email,
        "success_url": success_url,
        "cancel_url": cancel_url,
    }

    session_payload["metadata"] = {"order_id": str(order_id)}

    session = stripe.checkout.Session.create(**session_payload)

    return session.url


def validate_completed_checkout_session(db: Session, session_object: dict) -> int:
    metadata = session_object.get("metadata", {}) or {}
    order_id_raw = metadata.get("order_id")
    try:
        order_id = int(order_id_raw)
    except (TypeError, ValueError):
        raise ValueError("Invalid order_id in Stripe metadata") from None

    order = get_order_with_details(db, order_id)
    if order is None:
        raise LookupError("Order not found")
    if (order.payment_method or "").lower() != "card":
        raise ValueError("Stripe session does not belong to a card order")
    if session_object.get("payment_status") != "paid":
        raise ValueError("Stripe checkout session is not paid")
    if (session_object.get("currency") or "").lower() != "eur":
        raise ValueError("Stripe checkout currency does not match the order")

    amount_total = session_object.get("amount_total")
    if not isinstance(amount_total, int):
        raise ValueError("Stripe checkout amount is missing")
    expected_amount = _to_cents(order.total_price or 0)
    if amount_total != expected_amount:
        raise ValueError("Stripe checkout amount does not match the order")

    client_reference_id = session_object.get("client_reference_id")
    if client_reference_id is not None and str(client_reference_id) != str(order_id):
        raise ValueError("Stripe checkout reference does not match the order")

    return order_id


def construct_webhook_event(payload: bytes, signature: str | None) -> dict:
    _configure_stripe()

    if APP_ENV in {"staging", "production"} and not STRIPE_WEBHOOK_SECRET:
        logger.critical(
            "Stripe webhook rejected in deployed environment: STRIPE_WEBHOOK_SECRET is missing"
        )
        raise ValueError(
            "Insecure configuration: STRIPE_WEBHOOK_SECRET is required in deployed environments"
        )

    if STRIPE_WEBHOOK_SECRET:
        if not signature:
            raise ValueError("Missing Stripe-Signature header")
        return stripe.Webhook.construct_event(payload, signature, STRIPE_WEBHOOK_SECRET)

    event = stripe.Event.construct_from(json.loads(payload.decode("utf-8")), stripe.api_key)
    return dict(event)
