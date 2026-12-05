import base64

import app.routers.settings as settings_router

PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
DEFAULTS = {"system_name": "ERP Loja", "primary_color": "#2459d3", "icon_url": None}


def test_public_branding_returns_defaults_without_auth(client):
    assert client.get("/api/settings/branding").json() == DEFAULTS


def test_update_settings_requires_admin(client, operator_headers):
    payload = {"system_name": "Loja da Ana", "primary_color": "#ff0000"}

    assert client.put("/api/settings", json=payload).status_code == 401
    assert client.put("/api/settings", json=payload, headers=operator_headers).status_code == 403


def test_admin_updates_name_and_color(client, admin_headers):
    response = client.put(
        "/api/settings",
        json={"system_name": "  Loja da Ana  ", "primary_color": "#AA00FF"},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    assert response.json() == {"system_name": "Loja da Ana", "primary_color": "#aa00ff", "icon_url": None}
    assert client.get("/api/settings/branding").json()["system_name"] == "Loja da Ana"


def test_update_settings_validates_input(client, admin_headers):
    invalid_color = client.put(
        "/api/settings",
        json={"system_name": "Loja", "primary_color": "vermelho"},
        headers=admin_headers,
    )
    short_color = client.put(
        "/api/settings",
        json={"system_name": "Loja", "primary_color": "#fff"},
        headers=admin_headers,
    )
    blank_name = client.put(
        "/api/settings",
        json={"system_name": "   ", "primary_color": "#112233"},
        headers=admin_headers,
    )
    no_name = client.put(
        "/api/settings", json={"primary_color": "#112233"}, headers=admin_headers
    )

    assert invalid_color.status_code == 400
    assert short_color.status_code == 400
    assert blank_name.status_code == 400
    assert no_name.status_code == 422


def test_icon_requires_admin(client, operator_headers):
    files = {"file": ("logo.png", PNG_BYTES, "image/png")}

    assert client.post("/api/settings/icon", files=files).status_code == 401
    assert client.post("/api/settings/icon", files=files, headers=operator_headers).status_code == 403


def test_upload_and_serve_icon(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(settings_router, "BRANDING_DIR", tmp_path)

    response = client.post(
        "/api/settings/icon",
        files={"file": ("logo.png", PNG_BYTES, "image/png")},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    icon_url = response.json()["icon_url"]
    assert icon_url.startswith("/settings/icon?v=")

    served = client.get("/api/settings/icon")
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"
    assert served.content == PNG_BYTES

    assert client.get("/api/settings/branding").json()["icon_url"] == icon_url


def test_upload_replaces_previous_icon(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(settings_router, "BRANDING_DIR", tmp_path)

    first = client.post(
        "/api/settings/icon",
        files={"file": ("a.png", PNG_BYTES, "image/png")},
        headers=admin_headers,
    )
    second = client.post(
        "/api/settings/icon",
        files={"file": ("b.png", PNG_BYTES, "image/png")},
        headers=admin_headers,
    )

    assert first.json()["icon_url"] != second.json()["icon_url"]
    assert len(list(tmp_path.iterdir())) == 1


def test_upload_rejects_invalid_types_and_sizes(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(settings_router, "BRANDING_DIR", tmp_path)

    text_file = client.post(
        "/api/settings/icon",
        files={"file": ("a.txt", b"texto", "text/plain")},
        headers=admin_headers,
    )
    empty_file = client.post(
        "/api/settings/icon",
        files={"file": ("a.png", b"", "image/png")},
        headers=admin_headers,
    )
    too_large = client.post(
        "/api/settings/icon",
        files={"file": ("big.png", b"0" * (1024 * 1024 + 1), "image/png")},
        headers=admin_headers,
    )

    assert text_file.status_code == 400
    assert empty_file.status_code == 400
    assert too_large.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_delete_icon_restores_default(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(settings_router, "BRANDING_DIR", tmp_path)
    client.post(
        "/api/settings/icon",
        files={"file": ("logo.png", PNG_BYTES, "image/png")},
        headers=admin_headers,
    )

    response = client.delete("/api/settings/icon", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["icon_url"] is None
    assert client.get("/api/settings/icon").status_code == 404
    assert list(tmp_path.iterdir()) == []


def test_icon_404_when_not_configured(client):
    assert client.get("/api/settings/icon").status_code == 404
