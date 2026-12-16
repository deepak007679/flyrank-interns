def test_pdf_export(client, auth_user):
    headers = auth_user["headers"]

    job_res = client.post("/api/jobs/", json={
        "title": "Lead Architect",
        "company": "ScaleUp",
        "description_text": "Seeking Python lead with FastAPI and PostgreSQL expertise."
    }, headers=headers)
    job_id = job_res.json()["id"]

    resume_res = client.post("/api/resumes/", json={
        "title": "Lead Resume",
        "contact_email": "lead@example.com",
        "contact_location": "Remote",
        "skills": ["Python", "FastAPI"],
        "experience": [],
        "education": [],
        "projects": []
    }, headers=headers)
    resume_id = resume_res.json()["id"]

    tailor_res = client.post("/api/tailor/generate", json={
        "resume_id": resume_id,
        "job_id": job_id
    }, headers=headers)
    tailored_id = tailor_res.json()["tailored_resume_id"]

    pdf_res = client.get(f"/api/export/{tailored_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    async_res = client.post(f"/api/export/{tailored_id}/async-pdf", headers=headers)
    assert async_res.status_code == 202
    assert async_res.json()["status"] == "processing"
