import os
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import TailoredResume, User
from app.services.pdf_report import generate_ats_resume_pdf
from app.services.background_worker import async_generate_pdf_task
from app.auth.deps import get_current_user

router = APIRouter(prefix="/api/export", tags=["Export & Reporting"])
ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "artifacts", "resumes")

@router.get("/{tailored_id}/pdf")
def export_pdf(
    tailored_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tailored = db.query(TailoredResume).filter(
        TailoredResume.id == tailored_id,
        TailoredResume.user_id == current_user.id
    ).first()
    if not tailored:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tailored resume not found")

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    pdf_filename = f"tailored_resume_{tailored_id}.pdf"
    pdf_path = os.path.join(ARTIFACTS_DIR, pdf_filename)
    
    generate_ats_resume_pdf(tailored.tailored_content, pdf_path)
    tailored.pdf_filename = pdf_filename
    db.commit()

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=pdf_filename,
        headers={"Content-Disposition": f"attachment; filename={pdf_filename}"}
    )

@router.post("/{tailored_id}/async-pdf", status_code=status.HTTP_202_ACCEPTED)
def export_pdf_async(
    tailored_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tailored = db.query(TailoredResume).filter(
        TailoredResume.id == tailored_id,
        TailoredResume.user_id == current_user.id
    ).first()
    if not tailored:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tailored resume not found")

    background_tasks.add_task(async_generate_pdf_task, tailored_id, db, ARTIFACTS_DIR)
    return {
        "status": "processing",
        "message": "PDF generation scheduled in background worker",
        "tailored_id": tailored_id,
        "download_url": f"/api/export/{tailored_id}/pdf"
    }
