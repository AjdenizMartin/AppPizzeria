import logging

import stripe
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.limiter import limiter
from app.core.observability import log_business_event
from app.schemas.payment import CheckoutRequest, CheckoutResponse
from app.services.order_service import mark_order_paid_after_checkout
from app.services.stripe_service import (
    StripeConfigurationError,
    construct_webhook_event,
    create_checkout_for_order,
    validate_completed_checkout_session,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["payments"])
MAX_STRIPE_WEBHOOK_BYTES = 256 * 1024
PUBLIC_PAYMENT_ERROR = (
    "Card payments are temporarily unavailable. Please try again later or choose cash."
)


@router.post("/create-checkout-session", response_model=CheckoutResponse)
@limiter.limit("10/minute")
def checkout(payload: CheckoutRequest, request: Request, db: Session = Depends(get_db)):
    try:
        url = create_checkout_for_order(db, order_id=payload.order_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except StripeConfigurationError as exc:
        logger.exception("Stripe checkout is unavailable because of server configuration")
        raise HTTPException(status_code=503, detail=PUBLIC_PAYMENT_ERROR) from exc
    except stripe.error.AuthenticationError as exc:
        logger.exception("Stripe authentication failed while creating a checkout session")
        raise HTTPException(status_code=503, detail=PUBLIC_PAYMENT_ERROR) from exc
    except stripe.error.StripeError as exc:
        logger.exception("Stripe failed while creating a checkout session")
        raise HTTPException(status_code=502, detail=PUBLIC_PAYMENT_ERROR) from exc

    log_business_event(
        event="payment_checkout_session_created",
        request=request,
        order_id=payload.order_id,
        payment_method="card",
    )

    return {"url": url}


@router.post("/stripe/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    payload = await request.body()
    if len(payload) > MAX_STRIPE_WEBHOOK_BYTES:
        raise HTTPException(status_code=413, detail="Stripe webhook payload is too large")

    try:
        event = construct_webhook_event(payload, stripe_signature)
    except ValueError as exc:
        detail = str(exc)
        if "STRIPE_WEBHOOK_SECRET" in detail or "Insecure configuration" in detail:
            raise HTTPException(status_code=503, detail=detail) from exc
        raise HTTPException(status_code=400, detail=detail) from exc
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=400, detail="Invalid Stripe signature") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid webhook payload: {exc}") from exc

    if event.get("type") != "checkout.session.completed":
        return {"ok": True, "ignored": True}

    session_object = event.get("data", {}).get("object", {})
    if not (session_object.get("metadata", {}) or {}).get("order_id"):
        return {"ok": True, "ignored": True}

    try:
        order_id = validate_completed_checkout_session(db, session_object)
        mark_order_paid_after_checkout(db, order_id=order_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    log_business_event(
        event="payment_webhook_completed",
        request=request,
        order_id=order_id,
        payment_method="card",
        status="accepted",
    )

    return {"ok": True}
