# BUILDLOG.md — AI Usage & Engineering Decisions

**Student:** Deepak R  
**Project:** Usage Metering & Billing Engine  
**Program:** FlyRank Backend Internship Capstone  

---

## 1. Overview of AI Partnership

This project was built adhering to the **4D AI Fluency Framework** (Delegation, Description, Discernment, Diligence). AI acted as a pair programmer for FastAPI boilerplate, SQLAlchemy schema definition, and Stripe signature verification math, while architectural decisions around integer money math, idempotency isolation, and quota boundary honesty were rigorously audited and directed.

---

## 2. Where AI Helped Most

1. **Stripe Webhook Signature Verification Logic:**
   - AI generated the initial cryptographic HMAC-SHA256 parsing routine for `t={timestamp},v1={signature}` headers, allowing secure verification against the shared webhook secret.
2. **FastAPI Route Architecture & Dependency Injection:**
   - Scaffolded clean dependency injection pipelines (`get_db`, `get_current_tenant`) separating authentication, request parsing, and database transactions.
3. **Pydantic Schemas for Usage Ingestion & Rollups:**
   - Created clear response models for granular monthly usage breakdowns (fresh input, cached input, output, reasoning tokens, and API calls).

---

## 3. Where AI Was Wrong or Hallucinated (And What I Fixed)

### Error 1: Floating-Point Arithmetic for Token Pricing
* **What AI initially suggested:** Using native Python `float` calculations like `cost = (tokens / 1_000_000) * 0.15`.
* **Why it failed:** IEEE 754 floating-point numbers inherently suffer from rounding errors (e.g., `10000 * 0.00000015` yielded `0.0015000000000000002`). In billing systems, fractional cents compound into auditing discrepancies and customer billing disputes.
* **My fix:** Rewrote the entire pricing engine to use **integer micro-USD** ($1 USD = 1,000,000 micro-USD) and integer cents ($1 USD = 100 cents). All token rates are expressed in micro-USD per thousand tokens, using integer floor division:
  ```python
  # Zero-float integer math
  fresh_micro = (fresh_input * RATE_FRESH_INPUT_PER_1K_MICRO_USD) // 1_000
  cached_micro = (cached_input * RATE_CACHED_INPUT_PER_1K_MICRO_USD) // 1_000
  output_micro = (output * RATE_OUTPUT_PER_1K_MICRO_USD) // 1_000
  reasoning_micro = (reasoning * RATE_REASONING_PER_1K_MICRO_USD) // 1_000
  ```

### Error 2: Post-Action Metering Instead of Pre-Action Quota Enforcement
* **What AI generated:** The AI recorded usage *after* running the billable action, and only checked if the tenant was over quota during subsequent requests.
* **Why it failed:** This violated Quota Boundary Honesty (Section 5). If a Free-tier tenant had used 999 calls, a request needing 50 calls would execute and finish before the system noticed they exceeded the 1,000 limit, effectively granting free unmetered overages.
* **My fix:** Built `enforce_quota_limits()` to run **before** any billable action occurs. If `current_usage + requested_units > quota_limit`, the system immediately raises `HTTP 429 Too Many Requests` without executing the action or incrementing counters.

### Error 3: FastAPI Header Default Binding in Unit Testing
* **What AI generated:** Defined route parameters as `idempotency_key: Optional[str] = Header(None)`. When called directly in Python tests, `idempotency_key` evaluated to FastAPI's `Header` sentinel object instead of `None`.
* **Why it failed:** SQLite crashed with `sqlite3.ProgrammingError: Error binding parameter 0: type 'Header' is not supported`.
* **My fix:** Added runtime sanitization:
  ```python
  clean_idemp_key = idempotency_key if (idempotency_key and isinstance(idempotency_key, str) and idempotency_key.strip()) else None
  ```

---

## 4. Explaining Key Code Lines (Evaluator Spot-Check Prep)

* **Exactly-Once Idempotency Record Storage (`services/metering.py:30-45`):**
  > *"When a request arrives with an `Idempotency-Key`, we first query the `idempotency_records` table by tenant ID and key. If an entry exists, we immediately return the cached response without running AI inference or inserting duplicate records into `usage_events`. If it's new, we execute the operation and atomically commit the response body to `idempotency_records` within the same transaction."*

* **Quota Boundary Check (`services/metering.py:60-78`):**
  > *"Before any inference occurs, `enforce_quota_limits` aggregates the tenant's current monthly usage using SQL `SUM()`. We check both account status (raising 402 if `past_due`) and quota boundaries (raising 429 if `current + requested > limit`). Call 1,000 succeeds; Call 1,001 returns 429."*

* **Stripe Webhook Signature Verification (`services/stripe_handler.py:25-45`):**
  > *"We parse the `Stripe-Signature` header to extract the UNIX timestamp and expected v1 hash. We recompute the HMAC-SHA256 signature using `f'{timestamp}.'.encode() + raw_body` and compare it using `hmac.compare_digest()` to prevent timing attacks. Any signature mismatch or expired timestamp returns HTTP 400."*
