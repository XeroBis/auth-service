from conftest import login, register


def test_register_with_pseudo_returns_it(client):
    resp = register(client, pseudo="Testy")
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "user@example.com"
    assert body["pseudo"] == "Testy"


def test_register_without_pseudo_defaults_to_none(client):
    resp = register(client)
    assert resp.status_code == 201
    assert resp.json()["pseudo"] is None


def test_register_wrong_secret_is_forbidden(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123"},
        headers={"X-Register-Secret": "wrong"},
    )
    assert resp.status_code == 403


def test_login_returns_pseudo(client):
    register(client, pseudo="Testy")
    resp = login(client)
    assert resp.status_code == 200
    assert resp.json()["pseudo"] == "Testy"


def test_me_returns_pseudo(client):
    register(client, pseudo="Testy")
    login(client)
    resp = client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json() == {"id": 1, "email": "user@example.com", "pseudo": "Testy"}


def test_me_without_session_is_unauthorized(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_patch_me_updates_pseudo(client):
    register(client, pseudo="Testy")
    login(client)
    csrf = client.cookies.get("csrf_token")

    resp = client.patch(
        "/api/auth/me",
        json={"pseudo": "NewNick"},
        headers={"x-csrf-token": csrf},
    )
    assert resp.status_code == 200
    assert resp.json()["pseudo"] == "NewNick"

    # persisted across a fresh lookup
    resp = client.get("/api/auth/me")
    assert resp.json()["pseudo"] == "NewNick"


def test_patch_me_without_csrf_header_is_forbidden(client):
    register(client, pseudo="Testy")
    login(client)
    resp = client.patch("/api/auth/me", json={"pseudo": "NewNick"})
    assert resp.status_code == 403


def test_internal_validate_forwards_pseudo_header(client):
    register(client, pseudo="Testy")
    login(client)
    resp = client.get("/internal/validate")
    assert resp.status_code == 204
    assert resp.headers["x-user-id"] == "1"
    assert resp.headers["x-user-email"] == "user@example.com"
    assert resp.headers["x-user-pseudo"] == "Testy"


def test_internal_validate_pseudo_header_empty_when_unset(client):
    register(client)
    login(client)
    resp = client.get("/internal/validate")
    assert resp.status_code == 204
    assert resp.headers["x-user-pseudo"] == ""


def test_internal_validate_without_session_is_unauthorized(client):
    resp = client.get("/internal/validate")
    assert resp.status_code == 401
