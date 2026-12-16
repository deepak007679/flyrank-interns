"""
Models, Schemas & Persistence Layer
FlyRank Capstone: Usage Metering & Billing Engine
Author: Deepak R
"""

import datetime
import uuid
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    create_engine, Column, String, Integer, BigInteger, Boolean,
    DateTime, ForeignKey, Text, JSON, Index
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from pydantic import BaseModel, Field

DATABASE_URL = "sqlite:///./billing_engine.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# -----------------------------------------------------------------------------
# SQLAlchemy Database Models (Money stored in integer micro-units & cents)
# -----------------------------------------------------------------------------
class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(String(50), primary_key=True, default=lambda: f"tenant_{uuid.uuid4().hex[:12]}")
    name = Column(String(100), nullable=False)
    api_key = Column(String(64), unique=True, index=True, nullable=False)
    plan = Column(String(20), default="free", nullable=False)  # "free" or "pro"
    status = Column(String(20), default="active", nullable=False)  # "active", "past_due", "canceled"
    stripe_customer_id = Column(String(100), nullable=True, index=True)
    stripe_subscription_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    usage_events = relationship("UsageEvent", back_populates="tenant", cascade="all, delete-orphan")


class UsageEvent(Base):
    __tablename__ = "usage_events"

    id = Column(String(50), primary_key=True, default=lambda: f"evt_{uuid.uuid4().hex[:12]}")
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=True, index=True)
    
    event_type = Column(String(50), nullable=False)  # "api_call", "ai_tokens"
    api_calls = Column(Integer, default=1)
    
    # Token breakdown (stored in integer counts)
    fresh_input_tokens = Column(Integer, default=0)
    cached_input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    reasoning_tokens = Column(Integer, default=0)  # Billed at output rate
    
    # Cost calculated in integer micro-dollars (1 USD = 1,000,000 micro-USD)
    cost_micro_usd = Column(BigInteger, default=0)
    
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    tenant = relationship("Tenant", back_populates="usage_events")

    __table_args__ = (
        Index("ix_tenant_timestamp", "tenant_id", "timestamp"),
        Index("ix_tenant_idempotency", "tenant_id", "idempotency_key"),
    )


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    key = Column(String(100), primary_key=True)
    tenant_id = Column(String(50), nullable=False, index=True)
    response_code = Column(Integer, nullable=False)
    response_body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class ProcessedWebhookEvent(Base):
    __tablename__ = "processed_webhook_events"

    event_id = Column(String(100), primary_key=True)
    event_type = Column(String(100), nullable=False)
    processed_at = Column(DateTime, default=datetime.datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


# -----------------------------------------------------------------------------
# Pydantic Schemas (API Boundary Contracts)
# -----------------------------------------------------------------------------
class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Text prompt to process")
    fresh_input_tokens: int = Field(default=100, ge=0)
    cached_input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=50, ge=0)
    reasoning_tokens: int = Field(default=0, ge=0)


class GenerateResponse(BaseModel):
    id: str
    status: str
    result: str
    tokens_used: int
    cost_micro_usd: int
    cost_formatted_usd: str
    idempotent_replay: bool = False


class QuotaUsageResponse(BaseModel):
    tenant_id: str
    plan: str
    status: str
    period: str
    api_calls: Dict[str, Any]
    ai_tokens: Dict[str, Any]
    total_cost_micro_usd: int
    total_cost_usd: float
