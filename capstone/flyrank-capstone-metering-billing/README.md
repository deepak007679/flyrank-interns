# Usage Metering & Billing Engine

Production-grade, zero-float SaaS metering and billing infrastructure with exactly-once idempotency guarantees, pre-action quota boundary enforcement, and cryptographically verified Stripe webhook synchronization.

Built for the **FlyRank Backend Internship Capstone** by **Deepak R**.

---

## 1. Core Capabilities & Architecture

1. **Exactly-Once Metering & Idempotency:** Guarantees zero double-charging. Network retries with the same `Idempotency-Key` return identical cached payloads with zero duplicate database rows.
2. **Quota Boundary Honesty:** Pre-action checks verify usage limits *before* permitting billable actions. Call 1,000 succeeds on the Free tier; Call 1,001 immediately returns `HTTP 429 Too Many Requests`. Delinquent accounts (`past_due`) return `HTTP 402 Payment Required`.
3. **Zero-Float Money Math:** All financial metrics are calculated and stored strictly in integer micro-USD ($1 = 1,000,000 \mu\text{USD}$) and integer cents ($1 = 100 \text{ cents}$). Eliminates all IEEE 754 floating-point rounding errors.
4. **Pinned Pricing Rules:**
   - Fresh input tokens: \$0.15 / 1M tokens ($150 \mu\text{USD}$ / 1K tokens)
   - Cached input tokens: 50% discount (\$0.075 / 1M tokens = $75 \mu\text{USD}$ / 1K tokens)
   - Output tokens: \$0.60 / 1M tokens ($600 \mu\text{USD}$ / 1K tokens)
   - Reasoning tokens: Counted at output token rate ($600 \mu\text{USD}$ / 1K tokens)
   - API call fee: \$0.000010 / call ($10 \mu\text{USD}$ / call)
5. **Stripe Webhook Synchronization & Replay Protection:** Verifies `Stripe-Signature` headers with HMAC-SHA256 and rejects replayed event payloads via `processed_webhook_events`. Dynamically synchronizes tier limits (`free` $\rightarrow$ `pro`).

---

## 2. System Architecture

```mermaid
flowchart TD
    Client[Client / SDK] -->|POST /generate with API-Key & Idempotency-Key| Auth[Tenant Authentication]
    Auth --> IdempCheck{Idempotency Key<br/>Already Cached?}
    
    IdempCheck -->|Yes: Hit| ReturnCached[Return Stored Response<br/>No DB Write, Zero Re-bill]
    
    IdempCheck -->|No: Miss| QuotaCheck{In-Quota?<br/>Current + Req <= Limit}
    QuotaCheck -->|Exceeded| Return429[HTTP 429 Too Many Requests]
    QuotaCheck -->|Past Due| Return402[HTTP 402 Payment Required]
    
    QuotaCheck -->|Allowed| Compute[Execute Action & Integer Money Math]
    Compute --> DBWrite[(Write UsageEvent & IdempotencyRecord)]
    DBWrite --> Return200[HTTP 200 Success Response]

    Stripe[Stripe Webhooks] -->|POST /webhooks/stripe| VerifyHMAC{Valid HMAC-SHA256<br/>Signature?}
    VerifyHMAC -->|Invalid| Return400[HTTP 400 Bad Request]
    VerifyHMAC -->|Valid| DedupCheck{Event ID in<br/>Processed Events?}
    DedupCheck -->|Duplicate| AckDup[Acknowledge Duplicate<br/>No Mutation]
    DedupCheck -->|New| SyncPlan[Update Tenant Plan & Quotas<br/>Free -> Pro]
```

---

## 3. Database Schema

- `tenants`: Multi-tenant records (`id`, `name`, `api_key`, `plan`, `status`, `stripe_customer_id`, `created_at`).
- `usage_events`: Granular append-only audit log (`id`, `tenant_id`, `event_type`, `api_calls`, `fresh_input_tokens`, `cached_input_tokens`, `output_tokens`, `reasoning_tokens`, `cost_micro_usd`, `timestamp`).
- `idempotency_records`: Cached idempotent responses (`idempotency_key`, `tenant_id`, `status_code`, `response_body`, `created_at`).
- `processed_webhook_events`: Webhook deduplication log (`event_id`, `event_type`, `processed_at`).

---

## 4. API Endpoints

| Method | Endpoint | Headers | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | None | Engine status, guarantees, and health check |
| `POST` | `/seed` | None | Reset and seed Free and Pro test tenants |
| `POST` | `/generate` | `X-API-Key`, `Idempotency-Key` (opt) | Billable AI generation with quota checks and metering |
| `GET` | `/usage` | `X-API-Key`, `month` (opt) | Aggregated monthly usage rollup and quota status |
| `POST` | `/webhooks/stripe` | `Stripe-Signature` | Cryptographically verified Stripe webhook ingestion |

---

## 5. Quickstart & Verification

### Prerequisites
- Python 3.10+
- Virtual environment (recommended)

### Installation
```bash
git clone https://github.com/deepak007679/flyrank-capstone-metering-billing.git
cd flyrank-capstone-metering-billing
pip install -r requirements.txt
cp .env.example .env
```

### Run the Server
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Run Acceptance Probes (5/5 Automated Tests)
```bash
python tests/test_probes.py
```

Expected Output:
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

## 6. Known Limitations & Production Roadmap

- **Storage Engine:** Configured for SQLite for zero-setup evaluation; in production, PostgreSQL with row-level locks or Redis-backed distributed locks (`SETNX`) should be used for concurrent idempotency reservations.
- **Clock Drift:** Stripe signature timestamps allow a $\pm 300\text{s}$ tolerance window; in high-frequency trading or distributed environments, strict NTP synchronization is required.
- **Tier Granularity:** Currently supports `free` and `pro` tiers; extensible to tiered custom enterprise contracts with custom SLA quotas.
