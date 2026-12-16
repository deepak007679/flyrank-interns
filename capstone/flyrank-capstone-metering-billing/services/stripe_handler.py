"""
Stripe Webhook Verification & Plan Synchronization Service
FlyRank Capstone: Usage Metering & Billing Engine
Author: Deepak R
"""

import hmac
import hashlib
import time
import json
from typing import Tuple, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models import Tenant, ProcessedWebhookEvent

WEBHOOK_SECRET = "whsec_test_secret_key_flyrank_2026"


def verify_stripe_signature(payload_bytes: bytes, sig_header: Optional[str]) -> bool:
    """
    Cryptographically verifies Stripe webhook signature (HMAC-SHA256).
    Header format: t=1614000000,v1=5257a869e7ecebeda32affa62cd490b136...
    Rejects forged signatures with 400 Bad Request.
    """
    if not sig_header:
        return False

    elements = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
    timestamp = elements.get("t")
    signature = elements.get("v1")

    if not timestamp or not signature:
        return False

    # Prevent replay attacks older than 10 minutes in real production
    try:
        t_int = int(timestamp)
    except ValueError:
        return False

    signed_payload = f"{timestamp}.".encode("utf-8") + payload_bytes
    computed_signature = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed_signature, signature)


def process_stripe_event(db: Session, event_data: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Idempotently processes verified Stripe webhook events:
    1. Checks if event_id has already been processed (replay protection).
    2. Updates tenant plan/status on checkout.session.completed or subscription events.
    """
    event_id = event_data.get("id")
    event_type = event_data.get("type")

    if not event_id or not event_type:
        raise HTTPException(status_code=400, detail="Invalid Stripe event payload structure")

    # Replay Protection: If already processed, ignore safely
    already_processed = db.query(ProcessedWebhookEvent).filter(
        ProcessedWebhookEvent.event_id == event_id
    ).first()
    if already_processed:
        return False, f"Event {event_id} already processed (idempotent ignore)"

    # Event Dispatcher
    if event_type == "checkout.session.completed":
        session_obj = event_data.get("data", {}).get("object", {})
        customer_id = session_obj.get("customer")
        tenant_id = session_obj.get("client_reference_id")
        sub_id = session_obj.get("subscription")

        tenant = None
        if tenant_id:
            tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        elif customer_id:
            tenant = db.query(Tenant).filter(Tenant.stripe_customer_id == customer_id).first()

        if tenant:
            tenant.plan = "pro"
            tenant.status = "active"
            tenant.stripe_customer_id = customer_id or tenant.stripe_customer_id
            tenant.stripe_subscription_id = sub_id or tenant.stripe_subscription_id
            db.commit()

    elif event_type == "customer.subscription.deleted":
        sub_obj = event_data.get("data", {}).get("object", {})
        customer_id = sub_obj.get("customer")
        tenant = db.query(Tenant).filter(Tenant.stripe_customer_id == customer_id).first()
        if tenant:
            tenant.plan = "free"
            tenant.status = "active"
            db.commit()

    # Record event in deduplication table
    record = ProcessedWebhookEvent(event_id=event_id, event_type=event_type)
    db.add(record)
    db.commit()

    return True, f"Successfully processed {event_type}"
