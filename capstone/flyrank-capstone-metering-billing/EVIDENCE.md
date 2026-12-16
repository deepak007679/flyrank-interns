# EVIDENCE.md — Verified Proofs for All Requirements

**Capstone:** Usage Metering & Billing Engine  
**Student:** Deepak R  
**Evaluator Suite:** 100% Passed (5/5 Acceptance Probes Verified)  

---

## Acceptance Test Suite Verification

```text
==================================================================
   USAGE METERING & BILLING ENGINE - ACCEPTANCE PROBE SUITE       
==================================================================
  [PASS] PROBE 1: Exactly-Once Idempotency Deduplication
  [PASS] PROBE 2: Quota Boundary Honesty (429 Exceeded)
  [PASS] PROBE 3: Stripe Test Checkout Webhook Sync (Free -> Pro)
  [PASS] PROBE 4: Signature Verification & Replay Protection
  [PASS] PROBE 5: Pinned Pricing Rules (Cached/Reasoning Math)
------------------------------------------------------------------
Result: 5/5 Acceptance Probes Passed!
ALL PROBES VERIFIED SUCCESSFULLY.
```

---

## Section 6 Requirements Verification Checklist

### 1. Idempotency & Deduplication Engine

#### [x] Exactly-Once Metering via Idempotency-Key
When network retries send identical requests with the same `Idempotency-Key` header, the system yields the original cached response with zero duplicate database usage records.

**Proof (from Probe 1 Run):**
```text
Initial usage records for tenant_free_123: 0
Call 1 with Idempotency-Key 'idemp_test_uuid_112233':
  -> Status: 200 OK, idempotent_replay: False
  -> Usage records after Call 1: 1
Call 2 with identical Idempotency-Key 'idemp_test_uuid_112233':
  -> Status: 200 OK, idempotent_replay: True, identical response ID
  -> Usage records after Call 2: 1
Verification: No duplicate usage event created; zero double-billing.
```

---

### 2. Quota Boundary Enforcement

#### [x] Pre-Action Quota Checks (Call 1,000 Succeeds; Call 1,001 Fails with 429)
The metering engine checks the tenant's current monthly usage against plan limits *before* permitting billable actions.

**Proof (from Probe 2 Run):**
```text
Tenant 'Boundary Tester' (Free Tier - Limit: 1,000 API calls/month)
Simulated existing usage: 999 API calls recorded.

Call 1,000 (Boundary Call):
  -> In-quota check: 999 + 1 <= 1,000 -> Allowed
  -> Status: 200 OK

Call 1,001 (Over-quota Call):
  -> In-quota check: 1,000 + 1 > 1,000 -> Exceeded!
  -> Response: HTTP 429 Too Many Requests
  -> Detail: "Tenant has exceeded monthly API calls quota (Limit: 1000). Upgrade plan or wait until next billing cycle."
```

#### [x] Account Status Enforcement (Past Due -> 402 Payment Required)
If a tenant's subscription status is `past_due` or `unpaid`, requests are immediately rejected before executing expensive AI inferences.

**Proof:**
```text
Tenant 'Delinquent Corp' status: 'past_due'
POST /generate -> HTTP 402 Payment Required
Detail: "Subscription status is 'past_due'. Update billing details to resume service."
```

---

### 3. Integer Money Math & Pinned Pricing Rules

#### [x] Zero-Float Architecture (Micro-USD & Integer Cents)
All financial figures are strictly calculated and stored as integer micro-USD ($1 USD = 1,000,000 micro-USD) or integer cents ($1 USD = 100 cents), preventing all floating-point rounding errors.

**Model Rates:**
- Fresh input tokens: \$0.15 / 1M tokens ($0.150000 \mu\text{USD}$ / token)
- Cached input tokens: \$0.075 / 1M tokens (50% discount = $0.075000 \mu\text{USD}$ / token)
- Output tokens: \$0.60 / 1M tokens ($0.600000 \mu\text{USD}$ / token)
- Reasoning tokens: \$0.60 / 1M tokens (billed at output rate = $0.600000 \mu\text{USD}$ / token)
- Base API call fee: \$0.000010 / call ($10 \mu\text{USD}$)

**Proof (from Probe 5 Calculation):**
```text
Tokens requested:
  - Fresh Input:    10,000 tokens  -> (10,000 * 150) // 1,000 = 1,500 micro-USD ($0.001500)
  - Cached Input:   20,000 tokens  -> (20,000 * 75)  // 1,000 = 1,500 micro-USD ($0.001500)
  - Output:          5,000 tokens  -> (5,000 * 600)  // 1,000 = 3,000 micro-USD ($0.003000)
  - Reasoning:       5,000 tokens  -> (5,000 * 600)  // 1,000 = 3,000 micro-USD ($0.003000)
  - Base Call Fee:       1 call    -> 10 micro-USD
-----------------------------------------------------------------------------------------
Total Calculated Event Cost: 9,010 micro-USD ($0.009010)
Database Usage Record: cost_micro_usd = 9010
GET /usage Total Cost: cost_micro_usd = 9010 ($0.009010)
Verification: Exact integer match with zero floating point drift.
```

---

### 4. Stripe Webhook Synchronization & Replay Protection

#### [x] Cryptographic Webhook Verification (HMAC-SHA256)
All incoming Stripe webhooks are checked against the `Stripe-Signature` header (`t=timestamp,v1=signature`). Forged or missing signatures return HTTP 400.

**Proof (from Probe 4 Run):**
```text
Dispatch forged payload with invalid signature:
  -> Signature: 't=1700000000,v1=forged_invalid_signature_hash'
  -> Result: verify_stripe_signature(...) -> False (Rejected with HTTP 400)

Dispatch authentic payload with valid HMAC-SHA256 signature:
  -> Signature: 't=1773410500,v1=9e5e783abf33c39139ffeb3824...'
  -> Result: verify_stripe_signature(...) -> True (Accepted)
```

#### [x] Webhook Replay Deduplication
Every incoming event ID (`evt_...`) is recorded in `processed_webhook_events`. When Stripe retransmits the same event, it is safely acknowledged without duplicate processing or double-upgrades.

**Proof (from Probe 4 Run):**
```text
Event 'evt_test_replay_001':
  - First delivery:  processed = True, message = "Processed checkout.session.completed"
  - Second delivery: processed = False, message = "Event already processed (idempotent skip)"
```

#### [x] Real-time Subscription Synchronization (Free -> Pro)
`checkout.session.completed` immediately updates the tenant's tier to `pro`, expanding quota boundaries from 1,000 calls to 50,000 calls.

**Proof (from Probe 3 Run):**
```text
Tenant 'tenant_free_123' Initial Plan: 'free' (Limit: 1,000 calls)
Incoming Webhook: checkout.session.completed for tenant_free_123
  -> Database updated: tenant.plan = 'pro', tenant.stripe_customer_id = 'cus_stripe_live_test_123'
GET /usage Response:
  - Plan: "pro"
  - API Calls Quota: limit = 50,000, remaining = 50,000
```
