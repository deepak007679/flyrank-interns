def test_ats_analysis_and_caching(client, auth_user):
    headers = auth_user["headers"]
    
    job_res = client.post("/api/jobs/", json={
        "title": "FastAPI Developer",
        "company": "StartupX",
        "description_text": "Looking for a developer with Python, FastAPI, Docker, and Redis skills."
    }, headers=headers)
    job_id = job_res.json()["id"]

    resume_res = client.post("/api/resumes/", json={
        "title": "Python Dev",
        "skills": ["Python", "FastAPI"],
        "summary": "Backend engineer with Python focus.",
        "experience": [],
        "education": [],
        "projects": []
    }, headers=headers)
    resume_id = resume_res.json()["id"]

    analyze_res = client.post("/api/tailor/analyze", json={
        "resume_id": resume_id,
        "job_id": job_id
    }, headers=headers)
    assert analyze_res.status_code == 200
    data = analyze_res.json()
    assert "overall_score" in data
    assert "python" in data["matched_skills"]
    assert "docker" in data["missing_skills"]

    # Second call should be served from cache
    analyze_res_2 = client.post("/api/tailor/analyze", json={
        "resume_id": resume_id,
        "job_id": job_id
    }, headers=headers)
    assert analyze_res_2.status_code == 200
    assert analyze_res_2.json()["cached"] is True

def test_tailor_generate_and_cost_log(client, auth_user):
    headers = auth_user["headers"]

    job_res = client.post("/api/jobs/", json={
        "title": "Cloud Engineer",
        "company": "CloudCorp",
        "description_text": "Requires deep knowledge of Python, Docker, Kubernetes, and AWS architecture."
    }, headers=headers)
    job_id = job_res.json()["id"]

    resume_res = client.post("/api/resumes/", json={
        "title": "Junior Dev",
        "skills": ["Python"],
        "summary": "Dev looking for opportunities.",
        "experience": [
            {
                "company": "ABC Corp",
                "role": "Intern",
                "start_date": "2024",
                "end_date": "2025",
                "bullets": ["worked on cloud services"]
            }
        ],
        "education": [],
        "projects": []
    }, headers=headers)
    resume_id = resume_res.json()["id"]

    gen_res = client.post("/api/tailor/generate", json={
        "resume_id": resume_id,
        "job_id": job_id
    }, headers=headers)
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    assert gen_data["ats_score_after"] >= gen_data["ats_score_before"]
    assert gen_data["tokens_used"] > 0

    costs_res = client.get("/api/tailor/costs", headers=headers)
    assert costs_res.status_code == 200
    assert len(costs_res.json()) >= 1
