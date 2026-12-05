# Padrões de código do backend (copie e adapte)

Exemplo de ponta a ponta: recurso "metas" (`goals`). Troque nomes pelos do seu domínio.

## 1. Modelo — `backend/app/models/goal.py`

```python
from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Goal(Base):
    __tablename__ = "goals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    target_amount: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    period: Mapped[str] = mapped_column(String(20), default="month")
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
```

Registro obrigatório em `backend/app/models/__init__.py` (acrescente uma linha):

```python
from app.models.goal import Goal  # noqa: F401
```

## 2. Schemas — `backend/app/schemas/goal.py`

```python
from pydantic import BaseModel, ConfigDict, Field

class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    target_amount: float = Field(gt=0)
    period: str = "month"

class GoalOut(GoalCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)
```

## 3. Router — `backend/app/routers/goals.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user
from app.models.goal import Goal
from app.models.user import User
from app.schemas.goal import GoalCreate, GoalOut

router = APIRouter(prefix="/api/goals", tags=["Metas"])

@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Goal).order_by(Goal.name).all()

@router.post("", response_model=GoalOut, status_code=201)
def create_goal(data: GoalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goal = Goal(**data.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal

@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: int, data: GoalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goal = db.get(Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada.")
    for key, value in data.model_dump().items():
        setattr(goal, key, value)
    db.commit()
    db.refresh(goal)
    return goal
```

Para restringir a administrador: `admin: User = Depends(require_admin)`.

## 4. Registro no `main.py`

Atualize o import e a linha de `include_router` (hoje uma única linha no fim de `main.py`):

```python
from app.routers import auth, products, dashboard, operations, settings, goals
...
app.include_router(auth.router); app.include_router(products.router); app.include_router(dashboard.router); app.include_router(operations.router); app.include_router(settings.router); app.include_router(goals.router)
```

## 5. Nova coluna em tabela existente (migração leve)

```python
# dentro do bloco `with engine.begin() as conn:` em main.py
if 'goals' in inspector.get_table_names():
    cols = {c['name'] for c in inspector.get_columns('goals')}
    if 'interval_days' not in cols:
        conn.execute(text('ALTER TABLE goals ADD COLUMN interval_days INTEGER NOT NULL DEFAULT 0'))
```

## 6. Teste — `backend/tests/test_goals.py`

As fixtures já configuram banco temporário isolado (ver `conftest.py`). Não crie engine própria.

```python
def test_create_list_goal(client, admin_headers):
    response = client.post(
        "/api/goals",
        json={"name": "Meta do mês", "target_amount": 5000, "period": "month"},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    goal = response.json()
    assert goal["name"] == "Meta do mês"
    assert isinstance(goal["id"], int)

    listed = client.get("/api/goals", headers=admin_headers).json()
    assert [g["name"] for g in listed] == ["Meta do mês"]

def test_goal_requires_auth(client):
    assert client.get("/api/goals").status_code == 401
    assert client.post("/api/goals", json={"name": "X", "target_amount": 1}).status_code == 401

def test_goal_validation(client, admin_headers):
    response = client.post(
        "/api/goals",
        json={"name": "", "target_amount": -1},
        headers=admin_headers,
    )
    assert response.status_code == 422

def test_update_unknown_goal_returns_404(client, admin_headers):
    response = client.put("/api/goals/9999", json={"name": "Nada", "target_amount": 1}, headers=admin_headers)
    assert response.status_code == 404
```

Fixtures úteis: `make_product(sku=..., stock_quantity=..., sale_price=...)`, `make_customer(name=...)`, `make_supplier(...)`, `make_operator()` (retorna headers de operador).

## 7. Rotas existentes (evite duplicar)

| Prefixo | Endpoints |
|---|---|
| `/api/auth` | GET `/setup-status`; POST `/register`, `/login`, `/users`; GET `/me`, `/users` |
| `/api/products` | GET/POST `""`; PUT `/{product_id}` |
| `/api/customers` | GET/POST `""` |
| `/api/suppliers` | GET/POST `""` |
| `/api/stock` | POST/GET `/movements` |
| `/api/sales` | POST/GET `""`; GET `/{sale_id}/items` |
| `/api/purchases` | POST/GET `""` |
| `/api/finance` | GET/POST `""`; PATCH `/{id}/pay`; DELETE `/{id}` |
| `/api/reports` | GET `/summary`, `/low-stock`, `/sales-series?period=day\|month\|year` |
| `/api/backup` | POST `""` |
| `/api/settings` | GET `/branding`, `/icon`; PUT `""`; POST/DELETE `/icon`; GET `/settings/icon` |

## 8. Comandos

```bash
cd backend
.venv/Scripts/python.exe -m pytest -q                      # no Windows/Git Bash
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Com banco temporário para experimentos (Git Bash):

```bash
DBWIN=$(cygpath -w "$(pwd)/../.tmp-e2e/e2e.db" | tr '\\' '/')
ERP_DATABASE_URL="sqlite:///$DBWIN" .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```
