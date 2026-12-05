import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import DATA_DIR, get_db
from app.dependencies import require_admin
from app.models.settings import AppSettings
from app.models.user import User

router = APIRouter(prefix="/api/settings", tags=["Configurações"])

BRANDING_DIR = DATA_DIR / "branding"
DEFAULT_NAME = "ERP Loja"
DEFAULT_COLOR = "#2459d3"
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
ALLOWED_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
}
MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml"}
MAX_ICON_BYTES = 1024 * 1024


class SettingsIn(BaseModel):
    system_name: str = Field(min_length=1, max_length=60)
    primary_color: str


def _branding(settings: AppSettings | None) -> dict:
    if not settings:
        return {"system_name": DEFAULT_NAME, "primary_color": DEFAULT_COLOR, "icon_url": None}
    return {
        "system_name": settings.system_name,
        "primary_color": settings.primary_color,
        "icon_url": f"/settings/icon?v={settings.icon_filename}" if settings.icon_filename else None,
    }


def _get_or_create(db: Session) -> AppSettings:
    settings = db.get(AppSettings, 1)
    if not settings:
        settings = AppSettings(id=1, system_name=DEFAULT_NAME, primary_color=DEFAULT_COLOR)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def _remove_icon_file(settings: AppSettings) -> None:
    if settings.icon_filename:
        (BRANDING_DIR / settings.icon_filename).unlink(missing_ok=True)


@router.get("/branding")
def public_branding(db: Session = Depends(get_db)):
    return _branding(db.get(AppSettings, 1))


@router.put("")
def update_settings(data: SettingsIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    name = data.system_name.strip()
    color = data.primary_color.strip()
    if not name:
        raise HTTPException(400, "Informe o nome do sistema.")
    if not COLOR_PATTERN.match(color):
        raise HTTPException(400, "Cor inválida. Use o formato hexadecimal, por exemplo #2459d3.")
    settings = _get_or_create(db)
    settings.system_name = name
    settings.primary_color = color.lower()
    db.commit()
    db.refresh(settings)
    return _branding(settings)


@router.post("/icon")
async def upload_icon(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    extension = ALLOWED_TYPES.get(file.content_type or "")
    if not extension:
        raise HTTPException(400, "Formato inválido. Envie um arquivo PNG, JPG, WEBP ou SVG.")
    content = await file.read(MAX_ICON_BYTES + 1)
    if not content:
        raise HTTPException(400, "Arquivo vazio.")
    if len(content) > MAX_ICON_BYTES:
        raise HTTPException(413, "O ícone deve ter no máximo 1 MB.")

    BRANDING_DIR.mkdir(parents=True, exist_ok=True)
    settings = _get_or_create(db)
    _remove_icon_file(settings)
    filename = f"icon-{uuid.uuid4().hex}{extension}"
    (BRANDING_DIR / filename).write_bytes(content)
    settings.icon_filename = filename
    db.commit()
    db.refresh(settings)
    return _branding(settings)


@router.delete("/icon")
def delete_icon(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    settings = _get_or_create(db)
    _remove_icon_file(settings)
    settings.icon_filename = None
    db.commit()
    db.refresh(settings)
    return _branding(settings)


@router.get("/icon")
def get_icon(db: Session = Depends(get_db)):
    settings = db.get(AppSettings, 1)
    if not settings or not settings.icon_filename:
        raise HTTPException(404, "Nenhum ícone configurado.")
    path = BRANDING_DIR / Path(settings.icon_filename).name
    if not path.is_file():
        raise HTTPException(404, "Nenhum ícone configurado.")
    return FileResponse(
        path,
        media_type=MEDIA_TYPES.get(path.suffix, "application/octet-stream"),
        headers={"Cache-Control": "no-cache"},
    )
