import sqlite3
from datetime import datetime

import app.backup as backup


def test_backup_requires_admin(client, admin_headers, operator_headers):
    assert client.post("/api/backup").status_code == 401
    assert client.post("/api/backup", headers=operator_headers).status_code == 403


def test_backup_creates_valid_copy(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "DATA_DIR", tmp_path)

    response = client.post("/api/backup", headers=admin_headers)

    assert response.status_code == 200, response.text
    payload = response.json()
    backup_file = tmp_path / "backups" / payload["file"]
    assert backup_file.exists()
    assert payload["file"].startswith("backup-erp-")
    assert payload["path"] == str(backup_file)
    with sqlite3.connect(backup_file) as conn:
        assert conn.execute("select 1").fetchone() == (1,)


def test_backup_without_database_returns_404(client, admin_headers, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "database_path", lambda: tmp_path / "missing.db")

    response = client.post("/api/backup", headers=admin_headers)

    assert response.status_code == 404


def test_automatic_backup_copies_current_data(client, admin_headers, make_product, tmp_path):
    make_product(sku="BKP-1")

    target = backup.create_backup(directory=tmp_path)

    with sqlite3.connect(target) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("SELECT sku FROM products").fetchall() == [("BKP-1",)]


def test_retention_keeps_newest_backups(tmp_path):
    files = []
    for day in range(1, 6):
        path = tmp_path / f"backup-erp-2026-12-0{day}-000000.db"
        path.write_bytes(b"x")
        files.append(path)

    removed = backup.prune_backups(tmp_path, keep=3)

    assert [path.name for path in removed] == [files[0].name, files[1].name]
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        files[2].name,
        files[3].name,
        files[4].name,
    ]


def test_retention_keeps_all_when_under_limit(tmp_path):
    path = tmp_path / "backup-erp-2026-12-04-120000.db"
    path.write_bytes(b"x")

    assert backup.prune_backups(tmp_path, keep=3) == []
    assert path.exists()


def test_next_run_at_follows_12h_boundaries():
    assert backup.next_run_at(datetime(2026, 12, 4, 0, 0), 12) == datetime(2026, 12, 4, 12, 0)
    assert backup.next_run_at(datetime(2026, 12, 4, 11, 59), 12) == datetime(2026, 12, 4, 12, 0)
    assert backup.next_run_at(datetime(2026, 12, 4, 12, 0), 12) == datetime(2026, 12, 5, 0, 0)
    assert backup.next_run_at(datetime(2026, 12, 4, 23, 59), 12) == datetime(2026, 12, 5, 0, 0)
    assert backup.next_run_at(datetime(2026, 12, 4, 13, 0), 6) == datetime(2026, 12, 4, 18, 0)


def test_scheduler_is_disabled_by_env(monkeypatch):
    monkeypatch.setenv("ERP_BACKUP_DISABLED", "1")

    assert backup.start_backup_scheduler() is None
