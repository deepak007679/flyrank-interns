import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    salt = Column(String(64), nullable=False)
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    tailored_resumes = relationship("TailoredResume", back_populates="user", cascade="all, delete-orphan")
    cost_logs = relationship("LLMCostLog", back_populates="user", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, default="")
    contact_email = Column(String(255), default="")
    contact_phone = Column(String(50), default="")
    contact_location = Column(String(100), default="")
    skills_json = Column(Text, default="[]")
    experience_json = Column(Text, default="[]")
    education_json = Column(Text, default="[]")
    projects_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="resumes")
    tailored_variants = relationship("TailoredResume", back_populates="base_resume", cascade="all, delete-orphan")

    @property
    def skills(self):
        try:
            return json.loads(self.skills_json)
        except Exception:
            return []

    @property
    def experience(self):
        try:
            return json.loads(self.experience_json)
        except Exception:
            return []

    @property
    def education(self):
        try:
            return json.loads(self.education_json)
        except Exception:
            return []

    @property
    def projects(self):
        try:
            return json.loads(self.projects_json)
        except Exception:
            return []


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255), default="")
    location = Column(String(100), default="Remote")
    description_text = Column(Text, nullable=False)
    extracted_skills_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    tailored_variants = relationship("TailoredResume", back_populates="job", cascade="all, delete-orphan")

    @property
    def extracted_skills(self):
        try:
            return json.loads(self.extracted_skills_json)
        except Exception:
            return []


class TailoredResume(Base):
    __tablename__ = "tailored_resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    base_resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)
    ats_score = Column(Float, nullable=False)
    tailored_content_json = Column(Text, nullable=False)
    diff_summary = Column(Text, default="")
    pdf_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="tailored_resumes")
    base_resume = relationship("Resume", back_populates="tailored_variants")
    job = relationship("JobDescription", back_populates="tailored_variants")

    @property
    def tailored_content(self):
        try:
            return json.loads(self.tailored_content_json)
        except Exception:
            return {}


class LLMCostLog(Base):
    __tablename__ = "llm_cost_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=True)
    operation = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="cost_logs")
