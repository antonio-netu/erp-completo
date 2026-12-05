from conftest import ADMIN


def test_setup_status_and_first_admin(client):
    assert client.get("/api/auth/setup-status").json() == {"needs_first_admin": True}

    response = client.post("/api/auth/register", json=ADMIN)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"
    assert body["user"]["email"] == "admin@teste.com"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]
    assert client.get("/api/auth/setup-status").json() == {"needs_first_admin": False}


def test_second_public_registration_is_forbidden(client, admin_headers):
    response = client.post(
        "/api/auth/register",
        json={"name": "Outro", "email": "outro@teste.com", "password": "senha12345"},
    )

    assert response.status_code == 403


def test_registration_validates_input(client):
    short_password = client.post(
        "/api/auth/register", json={"name": "A", "email": "a@a.com", "password": "123"}
    )

    assert short_password.status_code == 422
    assert client.get("/api/auth/setup-status").json() == {"needs_first_admin": True}


def test_registration_rejects_invalid_email(client):
    for email in ("sem-arroba", "pessoa@teste", "a b@teste.com"):
        response = client.post(
            "/api/auth/register",
            json={"name": "Admin Teste", "email": email, "password": "senha12345"},
        )
        assert response.status_code == 422, email

    assert client.get("/api/auth/setup-status").json() == {"needs_first_admin": True}


def test_login_success_and_failure(client, admin_headers):
    ok = client.post("/api/auth/login", json={"email": "admin@teste.com", "password": "senha12345"})
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    wrong_password = client.post(
        "/api/auth/login", json={"email": "admin@teste.com", "password": "errada123"}
    )
    assert wrong_password.status_code == 401

    unknown_email = client.post(
        "/api/auth/login", json={"email": "ninguem@teste.com", "password": "senha12345"}
    )
    assert unknown_email.status_code == 401


def test_login_is_case_insensitive_and_ignores_spaces(client, admin_headers):
    response = client.post(
        "/api/auth/login", json={"email": "  ADMIN@Teste.com ", "password": "senha12345"}
    )

    assert response.status_code == 200


def test_me_requires_valid_token(client, admin_headers):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalido"}).status_code == 401

    response = client.get("/api/auth/me", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["email"] == "admin@teste.com"
    assert response.json()["is_active"] is True


def test_admin_creates_operator_and_operator_has_limited_access(
    client, admin_headers, operator_headers
):
    assert client.post("/api/auth/users").status_code == 401

    duplicate = client.post(
        "/api/auth/users",
        json={"name": "Outro", "email": "operador@teste.com", "password": "senha12345"},
        headers=admin_headers,
    )
    assert duplicate.status_code == 409

    operator_creating_user = client.post(
        "/api/auth/users",
        json={"name": "Outro", "email": "outro@teste.com", "password": "senha12345"},
        headers=operator_headers,
    )
    assert operator_creating_user.status_code == 403

    assert client.get("/api/auth/users", headers=operator_headers).status_code == 403

    users = client.get("/api/auth/users", headers=admin_headers).json()
    assert {user["role"] for user in users} == {"admin", "operator"}


def test_inactive_user_cannot_login_nor_use_existing_token(client, admin_headers, make_operator):
    from app.database import SessionLocal
    from app.models.user import User

    operator_headers = make_operator(email="inativo@teste.com")

    with SessionLocal() as session:
        user = session.query(User).filter(User.email == "inativo@teste.com").one()
        user.is_active = False
        session.commit()

    login = client.post(
        "/api/auth/login", json={"email": "inativo@teste.com", "password": "senha12345"}
    )
    assert login.status_code == 403
    assert client.get("/api/auth/me", headers=operator_headers).status_code == 401
