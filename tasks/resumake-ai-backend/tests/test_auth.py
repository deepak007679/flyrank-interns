def test_register_user(client):
    res = client.post("/api/auth/register", json={
        "email": "newbie@example.com",
        "password": "secure_password_123",
        "full_name": "Newbie Dev"
    })
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newbie@example.com"

def test_register_duplicate_email(client):
    res = client.post("/api/auth/register", json={
        "email": "newbie@example.com",
        "password": "secure_password_123",
        "full_name": "Newbie Dev"
    })
    assert res.status_code == 400
    assert "already exists" in res.json()["detail"]

def test_login_success(client):
    res = client.post("/api/auth/login", json={
        "email": "newbie@example.com",
        "password": "secure_password_123"
    })
    assert res.status_code == 200
    assert "access_token" in res.json()

def test_login_invalid_password(client):
    res = client.post("/api/auth/login", json={
        "email": "newbie@example.com",
        "password": "wrong_password"
    })
    assert res.status_code == 401
