from conftest import login, register


def test_register_defaults_language_to_none(client):
    resp = register(client)
    assert resp.status_code == 201


def test_me_returns_language(client):
    register(client)
    login(client)
    resp = client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["language"] is None


def test_patch_language_updates_it(client):
    register(client)
    login(client)
    csrf = client.cookies.get("csrf_token")

    resp = client.patch(
        "/api/auth/me/language",
        json={"language": "en"},
        headers={"x-csrf-token": csrf},
    )
    assert resp.status_code == 200
    assert resp.json()["language"] == "en"

    # persisted across a fresh lookup
    resp = client.get("/api/auth/me")
    assert resp.json()["language"] == "en"


def test_patch_language_rejects_invalid_value(client):
    register(client)
    login(client)
    csrf = client.cookies.get("csrf_token")

    resp = client.patch(
        "/api/auth/me/language",
        json={"language": "de"},
        headers={"x-csrf-token": csrf},
    )
    assert resp.status_code == 422


def test_patch_language_without_csrf_header_is_forbidden(client):
    register(client)
    login(client)
    resp = client.patch("/api/auth/me/language", json={"language": "en"})
    assert resp.status_code == 403


def test_internal_validate_forwards_language_header(client):
    register(client)
    login(client)
    csrf = client.cookies.get("csrf_token")
    client.patch(
        "/api/auth/me/language",
        json={"language": "en"},
        headers={"x-csrf-token": csrf},
    )
    resp = client.get("/internal/validate")
    assert resp.status_code == 204
    assert resp.headers["x-user-language"] == "en"


def test_internal_validate_language_header_defaults_to_fr_when_unset(client):
    register(client)
    login(client)
    resp = client.get("/internal/validate")
    assert resp.status_code == 204
    assert resp.headers["x-user-language"] == "fr"
