import os
from sqlalchemy.orm import Session
from app.db.models import TailoredResume
from app.services.pdf_report import generate_ats_resume_pdf

def async_generate_pdf_task(tailored_id: int, db: Session, artifacts_dir: str):
    tailored = db.query(TailoredResume).filter(TailoredResume.id == tailored_id).first()
    if not tailored:
        return
    
    os.makedirs(artifacts_dir, exist_ok=True)
    pdf_filename = f"tailored_resume_{tailored_id}.pdf"
    pdf_path = os.path.join(artifacts_dir, pdf_filename)
    
    generate_ats_resume_pdf(tailored.tailored_content, pdf_path)
    tailored.pdf_filename = pdf_filename
    db.commit()
