"""
FastAPI Server: Usage Metering & Billing Engine
FlyRank Backend Capstone Project
Author: Deepak R
"""

import os
import datetime
import uuid
from typing import Optional, Dict, Any
from fastapi import (
    FastAPI, Request, Response, HTTPException, status, Depends, Header, Query
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from models import (
    init_db, SessionLocal, Tenant, UsageEvent, IdempotencyRecord, ProcessedWebhookEvent,
    GenerateRequest, GenerateResponse, QuotaUsageResponse
)
from services.pricing import (
    PLAN_QUOTAS, calculate_total_event_cost,
    calculate_token_cost_micro_usd
)
from services.metering import (
    get_idempotent_response, save_idempotent_response,
    enforce_quota_limits, get_tenant_current_month_usage
)
from services.stripe_handler import verify_stripe_signature, process_stripe_event

# Initialize database tables
init_db()

app = FastAPI(
    title="Usage Metering & Billing Engine",
    version="1.0.0",
    description="Production-grade SaaS metering and billing infrastructure with exactly-once idempotency, quota enforcement, and Stripe webhook synchronization."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_tenant(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db)
) -> Tenant:
    """Authenticates the tenant via API key header."""
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing required authentication header: 'X-API-Key'"
        )
    tenant = db.query(Tenant).filter(Tenant.api_key == x_api_key).first()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or revoked API Key"
        )
    return tenant


# -----------------------------------------------------------------------------
# 1. System Metadata & Root
# -----------------------------------------------------------------------------
@app.get("/", tags=["System"])
def read_root():
    return {
        "name": "Usage Metering & Billing Engine",
        "version": "1.0",
        "guarantees": [
            "Exactly-once metering via Idempotency-Key",
            "Pre-action quota boundary enforcement (429/402)",
            "Zero-float integer money math (micro-USD & cents)",
            "Cryptographically verified Stripe webhooks with deduplication"
        ]
    }


# -----------------------------------------------------------------------------
# 2. Billable Endpoint: Usage Metering with Idempotency & Quotas
# -----------------------------------------------------------------------------
@app.post(
    "/generate",
    response_model=GenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Billable Action: AI Generation",
    tags=["Metering"]
)
def generate_ai_response(
    payload: GenerateRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """
    Core Billable Action:
    1. Idempotency Check: Returns cached response on network retries; creates zero duplicate events.
    2. Quota Boundary Check: Enforces limits BEFORE recording usage (429/402).
    3. Money Math: Calculates cost with cached discounts and reasoning rules in integer micro-USD.
    4. Records usage event.
    """
    # 1. Clean and validate Idempotency Key
    clean_idemp_key = idempotency_key if (idempotency_key and isinstance(idempotency_key, str) and idempotency_key.strip()) else None
    if clean_idemp_key:
        cached = get_idempotent_response(db, clean_idemp_key, tenant.id)
        if cached:
            status_code, body = cached
            return body

    # 2. Total tokens requested
    total_requested_tokens = (
        payload.fresh_input_tokens +
        payload.cached_input_tokens +
        payload.output_tokens +
        payload.reasoning_tokens
    )

    # 3. Quota Boundary Enforcement
    enforce_quota_limits(
        db=db,
        tenant=tenant,
        requested_calls=1,
        requested_tokens=total_requested_tokens
    )

    # 4. Calculate Event Cost in Integer Micro-USD
    cost_micro = calculate_total_event_cost(
        api_calls=1,
        fresh_input=payload.fresh_input_tokens,
        cached_input=payload.cached_input_tokens,
        output=payload.output_tokens,
        reasoning=payload.reasoning_tokens
    )

    # 5. Store Usage Event
    event = UsageEvent(
        tenant_id=tenant.id,
        idempotency_key=clean_idemp_key,
        event_type="ai_tokens",
        api_calls=1,
        fresh_input_tokens=payload.fresh_input_tokens,
        cached_input_tokens=payload.cached_input_tokens,
        output_tokens=payload.output_tokens,
        reasoning_tokens=payload.reasoning_tokens,
        cost_micro_usd=cost_micro
    )
    db.add(event)
    db.commit()

    # 6. Format Response
    response_data = {
        "id": f"gen_{uuid.uuid4().hex[:10]}",
        "status": "completed",
        "result": f"Generated simulated response for: '{payload.prompt[:30]}...'",
        "tokens_used": total_requested_tokens,
        "cost_micro_usd": cost_micro,
        "cost_formatted_usd": f"${cost_micro / 1_000_000:.6f}",
        "idempotent_replay": False
    }

    # 7. Save Idempotent Record
    if clean_idemp_key:
        save_idempotent_response(
            db=db,
            idempotency_key=clean_idemp_key,
            tenant_id=tenant.id,
            response_code=200,
            response_body=response_data
        )

    return response_data


# -----------------------------------------------------------------------------
# 3. Usage & Quota Rollup
# -----------------------------------------------------------------------------
@app.get(
    "/usage",
    response_model=QuotaUsageResponse,
    summary="Current Month Quota & Cost Rollup",
    tags=["Usage & Billing"]
)
def get_usage(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """Rolls up current monthly usage against plan limits."""
    usage = get_tenant_current_month_usage(db, tenant.id)
    quotas = PLAN_QUOTAS.get(tenant.plan, PLAN_QUOTAS["free"])

    api_calls_limit = quotas["monthly_api_calls"]
    tokens_limit = quotas["monthly_ai_tokens"]

    return QuotaUsageResponse(
        tenant_id=tenant.id,
        plan=tenant.plan,
        status=tenant.status,
        period=datetime.datetime.utcnow().strftime("%Y-%m"),
        api_calls={
            "used": usage["used_calls"],
            "limit": api_calls_limit,
            "remaining": max(0, api_calls_limit - usage["used_calls"]),
            "percent_used": round((usage["used_calls"] / api_calls_limit) * 100, 2)
        },
        ai_tokens={
            "used": usage["used_tokens"],
            "limit": tokens_limit,
            "remaining": max(0, tokens_limit - usage["used_tokens"]),
            "percent_used": round((usage["used_tokens"] / tokens_limit) * 100, 2)
        },
        total_cost_micro_usd=usage["total_cost_micro_usd"],
        total_cost_usd=round(usage["total_cost_micro_usd"] / 1_000_000, 6)
    )


# -----------------------------------------------------------------------------
# 4. Stripe Webhook Endpoint (Test Mode)
# -----------------------------------------------------------------------------
@app.post("/webhooks/stripe", tags=["Stripe Integration"])
async def handle_stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(None, alias="stripe-signature"),
    db: Session = Depends(get_db)
):
    """
    Catches and verifies signed Stripe webhooks:
    1. Signature Verification: Rejects bad/forged signatures with 400.
    2. Deduplication: Replayed events processed only once.
    3. Synchronization: Updates tenant subscription and plan status.
    """
    raw_body = await request.body()

    # 1. Cryptographic Signature Verification
    if not verify_stripe_signature(raw_body, stripe_signature):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing Stripe webhook signature"
        )

    # 2. Parse Event JSON
    try:
        import json
        event_data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Malformed JSON in webhook body")

    # 3. Process & Deduplicate Event
    processed, message = process_stripe_event(db, event_data)
    return {"status": "success", "processed": processed, "message": message}


# -----------------------------------------------------------------------------
# 5. Database Seed Endpoint
# -----------------------------------------------------------------------------
@app.post("/seed", tags=["Admin"])
def seed_database(db: Session = Depends(get_db)):
    """Seeds Tenant Free and Tenant Pro for testing."""
    db.query(UsageEvent).delete()
    db.query(IdempotencyRecord).delete()
    db.query(ProcessedWebhookEvent).delete()
    db.query(Tenant).delete()
    db.commit()

    tenant_free = Tenant(
        id="tenant_free_123",
        name="Acme Free Tier User",
        api_key="free-tenant-key",
        plan="free",
        status="active"
    )

    tenant_pro = Tenant(
        id="tenant_pro_456",
        name="Enterprise Pro Corp",
        api_key="pro-tenant-key",
        plan="pro",
        status="active",
        stripe_customer_id="cus_test_pro_456"
    )

    db.add(tenant_free)
    db.add(tenant_pro)
    db.commit()

    return {
        "status": "seeded",
        "tenants": [
            {"id": tenant_free.id, "key": tenant_free.api_key, "plan": tenant_free.plan},
            {"id": tenant_pro.id, "key": tenant_pro.api_key, "plan": tenant_pro.plan}
        ]
    }
