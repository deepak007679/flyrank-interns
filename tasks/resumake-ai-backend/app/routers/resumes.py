import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Resume, User
from app.schemas.resume import ResumeCreate, ResumeUpdate, ResumeResponse
from app.auth.deps import get_current_user

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])

@router.post("/", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
def create_resume(
    resume_in: ResumeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = Resume(
        user_id=current_user.id,
        title=resume_in.title,
        summary=resume_in.summary,
        contact_email=resume_in.contact_email or current_user.email,
        contact_phone=resume_in.contact_phone,
        contact_location=resume_in.contact_location,
        skills_json=json.dumps(resume_in.skills),
        experience_json=json.dumps([e.model_dump() for e in resume_in.experience]),
        education_json=json.dumps([e.model_dump() for e in resume_in.education]),
        projects_json=json.dumps([p.model_dump() for p in resume_in.projects])
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return ResumeResponse(
        id=resume.id,
        user_id=resume.user_id,
        title=resume.title,
        summary=resume.summary,
        contact_email=resume.contact_email,
        contact_phone=resume.contact_phone,
        contact_location=resume.contact_location,
        skills=resume.skills,
        experience=resume.experience,
        education=resume.education,
        projects=resume.projects
    )

@router.get("/", response_model=List[ResumeResponse])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    return [
        ResumeResponse(
            id=r.id,
            user_id=r.user_id,
            title=r.title,
            summary=r.summary,
            contact_email=r.contact_email,
            contact_phone=r.contact_phone,
            contact_location=r.contact_location,
            skills=r.skills,
            experience=r.experience,
            education=r.education,
            projects=r.projects
        ) for r in resumes
    ]

@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return ResumeResponse(
        id=resume.id,
        user_id=resume.user_id,
        title=resume.title,
        summary=resume.summary,
        contact_email=resume.contact_email,
        contact_phone=resume.contact_phone,
        contact_location=resume.contact_location,
        skills=resume.skills,
        experience=resume.experience,
        education=resume.education,
        projects=resume.projects
    )

@router.put("/{resume_id}", response_model=ResumeResponse)
def update_resume(
    resume_id: int,
    resume_in: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    
    resume.title = resume_in.title
    resume.summary = resume_in.summary
    resume.contact_email = resume_in.contact_email
    resume.contact_phone = resume_in.contact_phone
    resume.contact_location = resume_in.contact_location
    resume.skills_json = json.dumps(resume_in.skills)
    resume.experience_json = json.dumps([e.model_dump() for e in resume_in.experience])
    resume.education_json = json.dumps([e.model_dump() for e in resume_in.education])
    resume.projects_json = json.dumps([p.model_dump() for p in resume_in.projects])
    
    db.commit()
    db.refresh(resume)
    return ResumeResponse(
        id=resume.id,
        user_id=resume.user_id,
        title=resume.title,
        summary=resume.summary,
        contact_email=resume.contact_email,
        contact_phone=resume.contact_phone,
        contact_location=resume.contact_location,
        skills=resume.skills,
        experience=resume.experience,
        education=resume.education,
        projects=resume.projects
    )

@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    db.delete(resume)
    db.commit()
    return None
