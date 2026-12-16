"""
Metering, Idempotency & Quota Enforcement Engine
FlyRank Capstone: Usage Metering & Billing Engine
Author: Deepak R
"""

import datetime
import json
from typing import Tuple, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from models import Tenant, UsageEvent, IdempotencyRecord
from services.pricing import PLAN_QUOTAS, calculate_total_event_cost


# -----------------------------------------------------------------------------
# 1. Idempotency Manager (Prevents Double Counting on Retries)
# -----------------------------------------------------------------------------
def get_idempotent_response(
    db: Session,
    idempotency_key: str,
    tenant_id: str
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """
    Checks if a request with this idempotency key was already executed for this tenant.
    Returns: (status_code, json_body) or None
    """
    record = db.query(IdempotencyRecord).filter(
        IdempotencyRecord.key == idempotency_key,
        IdempotencyRecord.tenant_id == tenant_id
    ).first()
    if record:
        data = json.loads(record.response_body)
        data["idempotent_replay"] = True
        return (record.response_code, data)
    return None


def save_idempotent_response(
    db: Session,
    idempotency_key: str,
    tenant_id: str,
    response_code: int,
    response_body: Dict[str, Any]
):
    """Saves the exact response body and status code for the idempotency key."""
    record = IdempotencyRecord(
        key=idempotency_key,
        tenant_id=tenant_id,
        response_code=response_code,
        response_body=json.dumps(response_body)
    )
    db.add(record)
    db.commit()


# -----------------------------------------------------------------------------
# 2. Monthly Usage Rollup
# -----------------------------------------------------------------------------
def get_tenant_current_month_usage(db: Session, tenant_id: str) -> Dict[str, int]:
    """Sums all usage events for the current calendar month."""
    now = datetime.datetime.utcnow()
    start_of_month = datetime.datetime(now.year, now.month, 1)

    result = db.query(
        func.coalesce(func.sum(UsageEvent.api_calls), 0).label("total_calls"),
        func.coalesce(func.sum(
            UsageEvent.fresh_input_tokens +
            UsageEvent.cached_input_tokens +
            UsageEvent.output_tokens +
            UsageEvent.reasoning_tokens
        ), 0).label("total_tokens"),
        func.coalesce(func.sum(UsageEvent.cost_micro_usd), 0).label("total_cost_micro_usd")
    ).filter(
        UsageEvent.tenant_id == tenant_id,
        UsageEvent.timestamp >= start_of_month
    ).first()

    return {
        "used_calls": int(result.total_calls or 0),
        "used_tokens": int(result.total_tokens or 0),
        "total_cost_micro_usd": int(result.total_cost_micro_usd or 0)
    }


# -----------------------------------------------------------------------------
# 3. Quota Boundary Enforcement (Pre-Action Validation)
# -----------------------------------------------------------------------------
def enforce_quota_limits(
    db: Session,
    tenant: Tenant,
    requested_calls: int = 1,
    requested_tokens: int = 0
):
    """
    Enforces honest boundary conditions:
    At 999 of 1,000 calls -> ALLOWED (call 1,000 succeeds).
    At 1,000 calls -> request 1,001 REJECTED with 429 Too Many Requests.
    Lapsed/past-due plans -> REJECTED with 402 Payment Required.
    """
    if tenant.status in ("past_due", "canceled"):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Subscription payment required. Account status is '{tenant.status}'. Please update payment method."
        )

    quotas = PLAN_QUOTAS.get(tenant.plan, PLAN_QUOTAS["free"])
    limit_calls = quotas["monthly_api_calls"]
    limit_tokens = quotas["monthly_ai_tokens"]

    usage = get_tenant_current_month_usage(db, tenant.id)
    new_call_count = usage["used_calls"] + requested_calls
    new_token_count = usage["used_tokens"] + requested_tokens

    # Check API Call Quota
    if new_call_count > limit_calls:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Usage quota exceeded",
                "resource": "api_calls",
                "current_usage": usage["used_calls"],
                "requested": requested_calls,
                "limit": limit_calls,
                "plan": tenant.plan,
                "message": f"Monthly API call allowance of {limit_calls:,} reached. Upgrade to Pro for 50,000 calls."
            }
        )

    # Check Token Quota
    if new_token_count > limit_tokens:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Usage quota exceeded",
                "resource": "ai_tokens",
                "current_usage": usage["used_tokens"],
                "requested": requested_tokens,
                "limit": limit_tokens,
                "plan": tenant.plan,
                "message": f"Monthly AI token allowance of {limit_tokens:,} reached. Upgrade to Pro for 5,000,000 tokens."
            }
        )
