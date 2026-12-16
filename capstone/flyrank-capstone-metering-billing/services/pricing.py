"""
Pricing Rules & Money Math Engine
FlyRank Capstone: Usage Metering & Billing Engine
Author: Deepak R
"""

from typing import Dict, Any

# -----------------------------------------------------------------------------
# Pinned Pricing Constants (Stored as Integers in micro-USD: 1 USD = 1,000,000 micro-USD)
# -----------------------------------------------------------------------------
# Token Pricing Rules:
# - Fresh Input:     $0.150 per 1,000,000 tokens  (150 micro-USD per 1,000 tokens)
# - Cached Input:    $0.075 per 1,000,000 tokens  (50% discount = 75 micro-USD per 1,000 tokens)
# - Output Tokens:   $0.600 per 1,000,000 tokens  (600 micro-USD per 1,000 tokens)
# - Reasoning:       Billed identically to output tokens (600 micro-USD per 1,000 tokens)
# - API Overhead:    $0.000010 per call           (10 micro-USD per call)

COST_PER_M_FRESH_INPUT = 150_000     # micro-USD per 1M
COST_PER_M_CACHED_INPUT = 75_000     # micro-USD per 1M (50% discount)
COST_PER_M_OUTPUT = 600_000          # micro-USD per 1M
COST_PER_M_REASONING = 600_000       # micro-USD per 1M (reasoning counts as output)
COST_PER_API_CALL = 10               # micro-USD per API call

PLAN_QUOTAS = {
    "free": {
        "monthly_api_calls": 1_000,
        "monthly_ai_tokens": 100_000,
        "monthly_fee_cents": 0
    },
    "pro": {
        "monthly_api_calls": 50_000,
        "monthly_ai_tokens": 5_000_000,
        "monthly_fee_cents": 4_900  # $49.00 / month
    }
}


def calculate_token_cost_micro_usd(
    fresh_input: int,
    cached_input: int,
    output: int,
    reasoning: int
) -> int:
    """
    Computes exact cost in integer micro-USD. Never uses floating-point money values.
    Formula:
    - Fresh Input: (fresh_tokens * 150,000) / 1,000,000
    - Cached Input: (cached_tokens * 75,000) / 1,000,000
    - Output: (output_tokens * 600,000) / 1,000,000
    - Reasoning: (reasoning_tokens * 600,000) / 1,000,000
    """
    fresh_cost = (fresh_input * COST_PER_M_FRESH_INPUT) // 1_000_000
    cached_cost = (cached_input * COST_PER_M_CACHED_INPUT) // 1_000_000
    output_cost = (output * COST_PER_M_OUTPUT) // 1_000_000
    reasoning_cost = (reasoning * COST_PER_M_REASONING) // 1_000_000
    
    return fresh_cost + cached_cost + output_cost + reasoning_cost


def calculate_total_event_cost(
    api_calls: int,
    fresh_input: int,
    cached_input: int,
    output: int,
    reasoning: int
) -> int:
    token_cost = calculate_token_cost_micro_usd(fresh_input, cached_input, output, reasoning)
    api_call_cost = api_calls * COST_PER_API_CALL
    return token_cost + api_call_cost
