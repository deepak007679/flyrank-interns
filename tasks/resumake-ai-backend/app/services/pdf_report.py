import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

def generate_ats_resume_pdf(resume_data: dict, output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    name_style = ParagraphStyle(
        "ATSName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#111827")
    )
    
    contact_style = ParagraphStyle(
        "ATSContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#4B5563")
    )

    heading_style = ParagraphStyle(
        "ATSHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=8,
        spaceAfter=3
    )

    body_style = ParagraphStyle(
        "ATSBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#374151")
    )

    subhead_style = ParagraphStyle(
        "ATSSubhead",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#111827")
    )

    story = []

    name = resume_data.get("contact_name", resume_data.get("title", "Candidate"))
    story.append(Paragraph(name.upper(), name_style))
    story.append(Spacer(1, 3))

    contact_parts = []
    if resume_data.get("contact_email"):
        contact_parts.append(resume_data["contact_email"])
    if resume_data.get("contact_phone"):
        contact_parts.append(resume_data["contact_phone"])
    if resume_data.get("contact_location"):
        contact_parts.append(resume_data["contact_location"])
    
    if contact_parts:
        story.append(Paragraph("  •  ".join(contact_parts), contact_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#9CA3AF"), spaceBefore=2, spaceAfter=8))

    summary = resume_data.get("summary", "")
    if summary:
        story.append(Paragraph("PROFESSIONAL SUMMARY", heading_style))
        story.append(Paragraph(summary, body_style))
        story.append(Spacer(1, 6))

    skills = resume_data.get("skills", [])
    if skills:
        story.append(Paragraph("TECHNICAL SKILLS", heading_style))
        story.append(Paragraph(f"<b>Core Competencies:</b> {', '.join(skills)}", body_style))
        story.append(Spacer(1, 6))

    experience = resume_data.get("experience", [])
    if experience:
        story.append(Paragraph("PROFESSIONAL EXPERIENCE", heading_style))
        for exp in experience:
            header_line = f"{exp.get('role', '')}  |  <b>{exp.get('company', '')}</b>  <i>({exp.get('start_date', '')} - {exp.get('end_date', 'Present')})</i>"
            story.append(Paragraph(header_line, subhead_style))
            for bullet in exp.get("bullets", []):
                story.append(Paragraph(f"• {bullet}", body_style))
            story.append(Spacer(1, 4))

    projects = resume_data.get("projects", [])
    if projects:
        story.append(Paragraph("TECHNICAL PROJECTS", heading_style))
        for proj in projects:
            tech = f" <i>[{', '.join(proj.get('tech_stack', []))}]</i>" if proj.get("tech_stack") else ""
            story.append(Paragraph(f"<b>{proj.get('name', '')}</b>{tech}", subhead_style))
            for bullet in proj.get("bullets", []):
                story.append(Paragraph(f"• {bullet}", body_style))
            story.append(Spacer(1, 4))

    education = resume_data.get("education", [])
    if education:
        story.append(Paragraph("EDUCATION", heading_style))
        for edu in education:
            edu_line = f"<b>{edu.get('degree', '')} in {edu.get('field', '')}</b> — {edu.get('institution', '')} ({edu.get('graduation_year', '')})"
            story.append(Paragraph(edu_line, body_style))
            story.append(Spacer(1, 2))

    doc.build(story)
    return output_path
