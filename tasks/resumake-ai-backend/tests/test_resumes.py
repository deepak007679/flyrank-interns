def test_create_and_get_resume(client, auth_user):
    headers = auth_user["headers"]
    payload = {
        "title": "Software Engineer Resume",
        "summary": "Proficient backend developer.",
        "contact_email": "testuser@example.com",
        "contact_phone": "1234567890",
        "contact_location": "Bengaluru",
        "skills": ["Python", "FastAPI", "SQL"],
        "experience": [],
        "education": [],
        "projects": []
    }
    create_res = client.post("/api/resumes/", json=payload, headers=headers)
    assert create_res.status_code == 201
    resume_id = create_res.json()["id"]

    get_res = client.get(f"/api/resumes/{resume_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Software Engineer Resume"

def test_unauthorized_access_fails(client):
    res = client.get("/api/resumes/")
    assert res.status_code == 401
