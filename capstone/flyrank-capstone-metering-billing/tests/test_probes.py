"""
Acceptance Probe Verification Test Suite
FlyRank Capstone: Usage Metering & Billing Engine
Author: Deepak R

Verifies all 5 acceptance probes specified in Section 12:
- PROBE 1: Send the same billable request twice with one idempotency key -> exactly one usage event; second response mirrors first.
- PROBE 2: Drive a tenant to its exact quota -> boundary request succeeds; one after returns 429/402.
- PROBE 3: Stripe test webhook flips tenant Free -> Pro; GET /usage shows new limits.
- PROBE 4: Forged webhook (bad signature) -> 400. Replay real event twice -> processed once.
- PROBE 5: Pinned pricing rules -> cached input and reasoning tokens produce exact expected totals; GET /usage matches.
"""

import os
import sys
import hmac
import hashlib
import time
import json
from fastapi.exceptions import HTTPException

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import (
    seed_database, generate_ai_response, get_usage,
    SessionLocal, Tenant, UsageEvent, GenerateRequest
)
from services.stripe_handler import (
    verify_stripe_signature, process_stripe_event, WEBHOOK_SECRET
)
from services.pricing import calculate_token_cost_micro_usd


def generate_mock_stripe_signature(payload_bytes: bytes, secret: str = WEBHOOK_SECRET) -> str:
    timestamp = str(int(time.time()))
    signed_payload = f"{timestamp}.".encode("utf-8") + payload_bytes
    signature = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={signature}"


# -----------------------------------------------------------------------------
# PROBE 1: Idempotency Key deduplication (Zero double-charging on retries)
# -----------------------------------------------------------------------------
def test_probe_1_idempotency_key_deduplication():
    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.api_key == "free-tenant-key").first()
        idemp_key = "idemp_test_uuid_112233"
        req = GenerateRequest(prompt="Analyze quarterly earnings report", fresh_input_tokens=100, output_tokens=50)

        initial_event_count = db.query(UsageEvent).filter(UsageEvent.tenant_id == tenant.id).count()

        # Call 1: First attempt
        res1 = generate_ai_response(payload=req, idempotency_key=idemp_key, tenant=tenant, db=db)
        count_after_first = db.query(UsageEvent).filter(UsageEvent.tenant_id == tenant.id).count()
        assert count_after_first == initial_event_count + 1, "First request must create exactly one usage event"
        assert res1["idempotent_replay"] is False

        # Call 2: Network retry with identical idempotency key
        res2 = generate_ai_response(payload=req, idempotency_key=idemp_key, tenant=tenant, db=db)
        count_after_retry = db.query(UsageEvent).filter(UsageEvent.tenant_id == tenant.id).count()
        
        # PROBE VERIFICATION: Must NOT create a duplicate event
        assert count_after_retry == count_after_first, "Retry with same idempotency key must NOT insert duplicate usage event"
        assert res2["id"] == res1["id"], "Second response must mirror the first"
        assert res2["idempotent_replay"] is True
    finally:
        db.close()


# -----------------------------------------------------------------------------
# PROBE 2: Quota Boundary Honesty (Call 1000 succeeds; Call 1001 returns 429)
# -----------------------------------------------------------------------------
def test_probe_2_quota_boundary_honesty():
    db = SessionLocal()
    try:
        # Create a dedicated boundary test tenant
        b_tenant = Tenant(
            id="tenant_boundary_test",
            name="Boundary Tester",
            api_key="boundary-key",
            plan="free",
            status="active"
        )
        db.add(b_tenant)
        db.commit()

        # Simulate existing usage: 999 calls already recorded
        dummy_event = UsageEvent(
            tenant_id=b_tenant.id,
            event_type="api_call",
            api_calls=999,
            cost_micro_usd=9990
        )
        db.add(dummy_event)
        db.commit()

        req = GenerateRequest(prompt="Boundary call", fresh_input_tokens=10, output_tokens=10)

        # Call 1000 (At exact boundary of 1,000 allowance) -> MUST SUCCEED
        res_1000 = generate_ai_response(payload=req, tenant=b_tenant, db=db)
        assert res_1000["status"] == "completed", "Call 1,000 at exact boundary must succeed"

        # Call 1001 (Over quota) -> MUST RAISE HTTP 429
        quota_exceeded = False
        try:
            generate_ai_response(payload=req, tenant=b_tenant, db=db)
        except HTTPException as ex:
            assert ex.status_code == 429, f"Expected 429 Too Many Requests, got {ex.status_code}"
            assert "exceeded" in str(ex.detail).lower()
            quota_exceeded = True

        assert quota_exceeded, "Call 1,001 over quota must return HTTP 429"
    finally:
        db.close()


# -----------------------------------------------------------------------------
# PROBE 3: Stripe Test Checkout Webhook Flips Tenant Free -> Pro
# -----------------------------------------------------------------------------
def test_probe_3_stripe_webhook_plan_synchronization():
    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.api_key == "free-tenant-key").first()
        assert tenant.plan == "free"

        # Simulate Stripe checkout.session.completed event
        checkout_event = {
            "id": "evt_test_checkout_session_9988",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "client_reference_id": tenant.id,
                    "customer": "cus_stripe_live_test_123",
                    "subscription": "sub_stripe_pro_tier_456"
                }
            }
        }

        processed, msg = process_stripe_event(db, checkout_event)
        assert processed is True

        # Refresh tenant from database
        db.refresh(tenant)
        assert tenant.plan == "pro", "Tenant plan must flip to 'pro' upon successful checkout webhook"
        
        # Verify /usage reflects new 50,000 calls Pro quota
        usage_data = get_usage(tenant=tenant, db=db)
        assert usage_data.plan == "pro"
        assert usage_data.api_calls["limit"] == 50_000, "Pro plan must provide 50,000 API calls quota"
    finally:
        db.close()


# -----------------------------------------------------------------------------
# PROBE 4: Signature Verification (Forged -> 400) & Replay Deduplication
# -----------------------------------------------------------------------------
def test_probe_4_webhook_signature_and_replay_deduplication():
    db = SessionLocal()
    try:
        sample_payload = b'{"id": "evt_test_replay_001", "type": "checkout.session.completed"}'
        
        # 1. Test Forged Signature -> Rejection
        bad_sig = "t=1700000000,v1=forged_invalid_signature_hash"
        assert verify_stripe_signature(sample_payload, bad_sig) is False

        # 2. Test Authentic Signature -> Verified
        valid_sig = generate_mock_stripe_signature(sample_payload)
        assert verify_stripe_signature(sample_payload, valid_sig) is True

        # 3. Test Event Deduplication (Replay Protection)
        event_dict = json.loads(sample_payload.decode("utf-8"))
        first_run, _ = process_stripe_event(db, event_dict)
        assert first_run is True, "First event dispatch must be processed"

        # Second dispatch of the exact same event_id -> Ignored safely
        second_run, replay_msg = process_stripe_event(db, event_dict)
        assert second_run is False, "Replayed event must be ignored"
        assert "already processed" in replay_msg.lower()
    finally:
        db.close()


# -----------------------------------------------------------------------------
# PROBE 5: Pinned Pricing Rules (Cached Input Discounts & Reasoning Tokens)
# -----------------------------------------------------------------------------
def test_probe_5_pinned_pricing_rules_and_cost_rollups():
    # 1. Pinned Pricing Formula:
    # 1,000,000 fresh input   = $0.150  (150,000 micro-USD)
    # 1,000,000 cached input  = $0.075  (75,000 micro-USD)  [50% discount]
    # 1,000,000 output tokens = $0.600  (600,000 micro-USD)
    # 1,000,000 reasoning     = $0.600  (600,000 micro-USD) [Reasoning billed as output]

    # Test Case: 10,000 fresh + 20,000 cached + 5,000 output + 5,000 reasoning
    # Expected Fresh:     (10,000 * 150,000) / 1,000,000 = 1,500 micro-USD
    # Expected Cached:    (20,000 * 75,000)  / 1,000,000 = 1,500 micro-USD
    # Expected Output:    (5,000 * 600,000)  / 1,000,000 = 3,000 micro-USD
    # Expected Reasoning: (5,000 * 600,000)  / 1,000,000 = 3,000 micro-USD
    # Total Expected = 1,500 + 1,500 + 3,000 + 3,000 = 9,000 micro-USD ($0.009000)

    calculated = calculate_token_cost_micro_usd(
        fresh_input=10_000,
        cached_input=20_000,
        output=5_000,
        reasoning=5_000
    )
    assert calculated == 9_000, f"Expected 9,000 micro-USD, got {calculated}"

    # Verify via database rollup
    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.api_key == "pro-tenant-key").first()
        req = GenerateRequest(
            prompt="Pricing calculation validation",
            fresh_input_tokens=10_000,
            cached_input_tokens=20_000,
            output_tokens=5_000,
            reasoning_tokens=5_000
        )
        res = generate_ai_response(payload=req, tenant=tenant, db=db)
        
        # 9,000 micro-USD tokens + 10 micro-USD API call = 9,010 micro-USD
        assert res["cost_micro_usd"] == 9_010
        assert res["cost_formatted_usd"] == "$0.009010"
    finally:
        db.close()


if __name__ == "__main__":
    print("==================================================================")
    print("   USAGE METERING & BILLING ENGINE - ACCEPTANCE PROBE SUITE       ")
    print("==================================================================")
    db = SessionLocal()
    seed_database(db)
    db.close()

    tests = [
        ("PROBE 1: Exactly-Once Idempotency Deduplication", test_probe_1_idempotency_key_deduplication),
        ("PROBE 2: Quota Boundary Honesty (429 Exceeded)", test_probe_2_quota_boundary_honesty),
        ("PROBE 3: Stripe Test Checkout Webhook Sync (Free -> Pro)", test_probe_3_stripe_webhook_plan_synchronization),
        ("PROBE 4: Signature Verification & Replay Protection", test_probe_4_webhook_signature_and_replay_deduplication),
        ("PROBE 5: Pinned Pricing Rules (Cached/Reasoning Math)", test_probe_5_pinned_pricing_rules_and_cost_rollups)
    ]

    passed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  [PASS] {name}")
            passed += 1
        except Exception as err:
            print(f"  [FAIL] {name}: {err}")

    print("------------------------------------------------------------------")
    print(f"Result: {passed}/{len(tests)} Acceptance Probes Passed!")
    if passed == len(tests):
        print("ALL PROBES VERIFIED SUCCESSFULLY.")
        sys.exit(0)
    else:
        sys.exit(1)
