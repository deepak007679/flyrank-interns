import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import JobDescription, User
from app.schemas.job import JobCreate, JobResponse
from app.services.ats_scorer import extract_tokens
from app.auth.deps import get_current_user

router = APIRouter(prefix="/api/jobs", tags=["Job Descriptions"])

@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    job_in: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    extracted_skills = sorted(list(extract_tokens(job_in.description_text)))
    job = JobDescription(
        title=job_in.title,
        company=job_in.company,
        location=job_in.location,
        description_text=job_in.description_text,
        extracted_skills_json=json.dumps(extracted_skills)
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        description_text=job.description_text,
        extracted_skills=job.extracted_skills
    )

@router.get("/", response_model=List[JobResponse])
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(JobDescription).all()
    return [
        JobResponse(
            id=j.id,
            title=j.title,
            company=j.company,
            location=j.location,
            description_text=j.description_text,
            extracted_skills=j.extracted_skills
        ) for j in jobs
    ]

@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        description_text=job.description_text,
        extracted_skills=job.extracted_skills
    )
