import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Resume, JobDescription, TailoredResume, LLMCostLog, User
from app.schemas.tailor import (
    ATSScoreBreakdown,
    TailorAnalyzeRequest,
    TailorGenerateRequest,
    TailorResponse,
    LLMCostLogResponse
)
from app.services.ats_scorer import calculate_ats_score
from app.services.llm_tailor import tailor_resume_bullets
from app.auth.deps import get_current_user

router = APIRouter(prefix="/api/tailor", tags=["Tailoring & ATS"])

@router.post("/analyze", response_model=ATSScoreBreakdown)
def analyze_ats(
    req: TailorAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == req.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    job = db.query(JobDescription).filter(JobDescription.id == req.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")

    resume_dict = {
        "title": resume.title,
        "summary": resume.summary,
        "skills": resume.skills,
        "experience": resume.experience,
        "education": resume.education,
        "projects": resume.projects
    }
    return calculate_ats_score(resume_dict, job.description_text)

@router.post("/generate", response_model=TailorResponse)
def generate_tailored_resume(
    req: TailorGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == req.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    job = db.query(JobDescription).filter(JobDescription.id == req.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")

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

    ats_before = calculate_ats_score(resume_dict, job.description_text).overall_score
    tailored_content, diff_summary, tokens, cost = tailor_resume_bullets(resume_dict, job, current_user, db)
    ats_after = calculate_ats_score(tailored_content, job.description_text).overall_score

    tailored_record = TailoredResume(
        user_id=current_user.id,
        base_resume_id=resume.id,
        job_id=job.id,
        ats_score=ats_after,
        tailored_content_json=json.dumps(tailored_content),
        diff_summary=diff_summary
    )
    db.add(tailored_record)
    db.commit()
    db.refresh(tailored_record)

    return TailorResponse(
        tailored_resume_id=tailored_record.id,
        ats_score_before=ats_before,
        ats_score_after=ats_after,
        tailored_content=tailored_content,
        diff_summary=diff_summary,
        tokens_used=tokens,
        estimated_cost_usd=cost,
        pdf_download_url=f"/api/export/{tailored_record.id}/pdf"
    )

@router.get("/costs", response_model=List[LLMCostLogResponse])
def get_llm_cost_audit(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logs = db.query(LLMCostLog).filter(LLMCostLog.user_id == current_user.id).order_by(LLMCostLog.created_at.desc()).all()
    return logs
