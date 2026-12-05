"""Backups consistentes do SQLite (manual e agendado a cada 12 horas)."""

import logging
import math
import os
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from app.database import DATA_DIR, engine

logger = logging.getLogger("erp.backup")

BACKUP_PREFIX = "backup-erp-"
DEFAULT_INTERVAL_HOURS = 12
DEFAULT_KEEP = 30


def database_path() -> Path:
    name = engine.url.database
    if not name:
        raise FileNotFoundError("Banco de dados SQLite não configurado.")
    return Path(name)


def backup_directory() -> Path:
    directory = Path(os.getenv("ERP_BACKUP_DIR") or DATA_DIR / "backups")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _read_int_env(name: str, default: int, minimum: int, maximum: int | None = None) -> int:
    try:
        value = int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default
    if value < minimum or (maximum is not None and value > maximum):
        return default
    return value


def interval_hours() -> int:
    return _read_int_env("ERP_BACKUP_INTERVAL_HOURS", DEFAULT_INTERVAL_HOURS, 1, 168)


def keep_count() -> int:
    return _read_int_env("ERP_BACKUP_KEEP", DEFAULT_KEEP, 1)


def create_backup(directory: Path | None = None) -> Path:
    """Cria uma copia consistente do banco atual usando a API de backup do SQLite."""
    source = database_path()
    if not source.exists():
        raise FileNotFoundError(source)
    target_dir = Path(directory) if directory is not None else backup_directory()
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    target = target_dir / f"{BACKUP_PREFIX}{stamp}.db"
    suffix = 1
    while target.exists():
        target = target_dir / f"{BACKUP_PREFIX}{stamp}-{suffix}.db"
        suffix += 1
    with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
        src.backup(dst)
    prune_backups(target_dir)
    logger.info("Backup criado em %s", target)
    return target


def prune_backups(directory: Path, keep: int | None = None) -> list[Path]:
    limit = keep if keep is not None else keep_count()
    files = sorted(directory.glob(f"{BACKUP_PREFIX}*.db"), key=lambda path: path.name)
    stale = files[:-limit] if len(files) > limit else []
    for path in stale:
        path.unlink(missing_ok=True)
    return stale


def latest_backup_time(directory: Path | None = None) -> datetime | None:
    target_dir = Path(directory) if directory is not None else backup_directory()
    files = list(target_dir.glob(f"{BACKUP_PREFIX}*.db"))
    if not files:
        return None
    newest = max(files, key=lambda path: path.stat().st_mtime)
    return datetime.fromtimestamp(newest.stat().st_mtime)


def next_run_at(now: datetime, hours: int) -> datetime:
    """Proximo horario alinhado a meia-noite (12h -> 00:00 e 12:00)."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    step = timedelta(hours=hours)
    steps = math.floor((now - midnight) / step) + 1
    return midnight + steps * step


def _run_scheduler(hours: int) -> None:
    try:
        latest = latest_backup_time()
        if latest is None or datetime.now() - latest >= timedelta(hours=hours):
            create_backup()
    except Exception:
        logger.exception("Falha ao criar o backup inicial")
    while True:
        now = datetime.now()
        delay = max((next_run_at(now, hours) - now).total_seconds(), 1)
        time.sleep(delay)
        try:
            create_backup()
        except Exception:
            logger.exception("Falha ao criar o backup automático")


def start_backup_scheduler() -> threading.Thread | None:
    if os.getenv("ERP_BACKUP_DISABLED"):
        return None
    thread = threading.Thread(
        target=_run_scheduler,
        args=(interval_hours(),),
        name="erp-backup",
        daemon=True,
    )
    thread.start()
    return thread
