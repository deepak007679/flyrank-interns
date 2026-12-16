import os
import sys
import json

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal, engine, Base
from app.db.models import User, Resume, JobDescription, TailoredResume, LLMCostLog
from app.auth.security import hash_password
from app.services.ats_scorer import calculate_ats_score
from app.services.llm_tailor import tailor_resume_bullets

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Clear existing demo data
    db.query(LLMCostLog).delete()
    db.query(TailoredResume).delete()
    db.query(Resume).delete()
    db.query(JobDescription).delete()
    db.query(User).delete()
    db.commit()

    print("==> Seeding Demo User...")
    hashed_pw, salt = hash_password("DemoPassword123!")
    user = User(
        email="alex@developer.com",
        hashed_password=hashed_pw,
        salt=salt,
        full_name="Alex Rivera"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"Created User: {user.email} (ID: {user.id})")

    print("==> Seeding Master Base Resume...")
    experience_data = [
        {
            "company": "Apex Cloud Systems",
            "role": "Backend Software Engineer Intern",
            "start_date": "Jan 2025",
            "end_date": "Jul 2025",
            "bullets": [
                "Worked on REST API services using Python and FastAPI for customer dashboards.",
                "Created automated database migrations and queries in SQLite and PostgreSQL.",
                "Fixed asynchronous task bugs in Redis background queue processing."
            ]
        }
    ]

    education_data = [
        {
            "institution": "Ramaiah University of Applied Sciences",
            "degree": "B.Tech",
            "field": "Computer Science & Engineering",
            "graduation_year": "2026"
        }
    ]

    projects_data = [
        {
            "name": "ResuMake AI Core",
            "tech_stack": ["Python", "FastAPI", "SQLAlchemy", "ReportLab"],
            "bullets": [
                "Architected ATS scoring and optimization engine with automated PDF report generation.",
                "Implemented JWT authentication and token usage cost logs."
            ]
        }
    ]

    resume = Resume(
        user_id=user.id,
        title="Full Stack & Backend Engineer - Master",
        summary="Enthusiastic backend engineer with hands-on experience building clean REST APIs and data processing workflows.",
        contact_email=user.email,
        contact_phone="+1 (555) 019-2834",
        contact_location="Bengaluru, India",
        skills_json=json.dumps(["Python", "FastAPI", "SQL", "PostgreSQL", "Git", "REST APIs", "Docker"]),
        experience_json=json.dumps(experience_data),
        education_json=json.dumps(education_data),
        projects_json=json.dumps(projects_data)
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    print(f"Created Base Resume: {resume.title} (ID: {resume.id})")

    print("==> Seeding Target Job Description...")
    job_desc = """TechFlow Solutions is hiring a Senior Backend Engineer.
Requirements:
- Deep expertise in Python, FastAPI, and SQLAlchemy ORM.
- Experience with microservices, Redis caching, Celery background jobs, and Docker.
- Strong proficiency in relational databases (PostgreSQL, SQLite) and writing unit testing with PyTest.
- Knowledge of JWT auth and CI/CD pipelines.
"""
    job = JobDescription(
        title="Senior Python Backend Engineer",
        company="TechFlow Solutions",
        location="Remote",
        description_text=job_desc,
        extracted_skills_json=json.dumps(["python", "fastapi", "sqlalchemy", "redis", "celery", "docker", "postgresql", "pytest", "jwt", "ci/cd"])
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    print(f"Created Target Job: {job.title} at {job.company} (ID: {job.id})")

    print("==> Running Initial ATS Audit & Tailoring...")
    resume_dict = {
        "title": resume.title,
        "summary": resume.summary,
        "contact_email": resume.contact_email,
        "contact_phone": resume.contact_phone,
        "contact_location": resume.contact_location,
        "skills": resume.skills,
        "experience": resume.experience,
        "education": resume.education,
        "projects": resume.projects
    }
    before_score = calculate_ats_score(resume_dict, job.description_text).overall_score
    tailored_content, diff_summary, tokens, cost = tailor_resume_bullets(resume_dict, job, user, db)
    after_score = calculate_ats_score(tailored_content, job.description_text).overall_score

    tailored_record = TailoredResume(
        user_id=user.id,
        base_resume_id=resume.id,
        job_id=job.id,
        ats_score=after_score,
        tailored_content_json=json.dumps(tailored_content),
        diff_summary=diff_summary
    )
    db.add(tailored_record)
    db.commit()
    db.refresh(tailored_record)

    print(f"Tailored Resume Created! ATS Score: {before_score}% -> {after_score}%")
    print(f"LLM Cost Log Recorded: {tokens} tokens (${cost})")
    print("\n==> Seed complete! Ready for 5-minute demo.")
    db.close()

if __name__ == "__main__":
    seed()
