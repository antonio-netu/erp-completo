import sqlite3

import app.routers.operations as operations


def test_backup_requires_admin(client, admin_headers, operator_headers):
    assert client.post("/api/backup").status_code == 401
    assert client.post("/api/backup", headers=operator_headers).status_code == 403


def test_backup_creates_valid_copy(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(operations, "DATA_DIR", tmp_path)
    sqlite3.connect(tmp_path / "erp.db").close()

    response = client.post("/api/backup", headers=admin_headers)

    assert response.status_code == 200, response.text
    backup_file = tmp_path / response.json()["file"]
    assert backup_file.exists()
    assert backup_file.name.startswith("backup-erp-")
    with sqlite3.connect(backup_file) as conn:
        assert conn.execute("select 1").fetchone() == (1,)


def test_backup_without_database_returns_404(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(operations, "DATA_DIR", tmp_path)

    response = client.post("/api/backup", headers=admin_headers)

    assert response.status_code == 404
