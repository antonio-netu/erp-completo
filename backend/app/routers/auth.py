from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenOut, UserOut
from app.core.security import hash_password, verify_password, create_access_token
from app.dependencies import get_current_user, require_admin

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])

@router.get("/setup-status")
def setup_status(db: Session = Depends(get_db)):
    return {"needs_first_admin": db.query(func.count(User.id)).scalar() == 0}

@router.post("/register", response_model=TokenOut)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    count = db.query(func.count(User.id)).scalar()
    if count > 0:
        raise HTTPException(status_code=403, detail="Após o primeiro acesso, somente o administrador pode cadastrar usuários.")
    email = data.email.strip().lower()
    user = User(name=data.name.strip(), email=email, password_hash=hash_password(data.password), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenOut(access_token=create_access_token(str(user.id)), user=user)

@router.post("/users", response_model=UserOut)
def create_user(data: RegisterRequest, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    email = data.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")
    user = User(name=data.name.strip(), email=email, password_hash=hash_password(data.password), role="operator")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Usuário inativo.")
    return TokenOut(access_token=create_access_token(str(user.id)), user=user)

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(User).order_by(User.name).all()
