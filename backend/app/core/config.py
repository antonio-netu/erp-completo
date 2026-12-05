from pathlib import Path
import secrets

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
SECRET_FILE = DATA_DIR / "secret.key"

def get_secret_key() -> str:
    if not SECRET_FILE.exists():
        SECRET_FILE.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    return SECRET_FILE.read_text(encoding="utf-8").strip()

SECRET_KEY = get_secret_key()
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60 * 8
