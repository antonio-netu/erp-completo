from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user
from app.models.goal import SalesGoal
from app.models.operations import Sale
from app.models.user import User
from app.schemas.goal import GoalCreate, GoalOut

router = APIRouter(prefix="/api/goals", tags=["Metas"])

def _achieved(db: Session, month: str) -> float:
    value = db.query(func.coalesce(func.sum(Sale.total), 0)).filter(
        func.strftime('%Y-%m', Sale.created_at, 'localtime') == month
    ).scalar()
    return round(float(value or 0), 2)

def _out(db: Session, goal: SalesGoal) -> GoalOut:
    return GoalOut(id=goal.id, month=goal.month, target_amount=goal.target_amount, achieved=_achieved(db, goal.month))

@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goals = db.query(SalesGoal).order_by(SalesGoal.month.desc()).limit(120).all()
    return [_out(db, goal) for goal in goals]

@router.post("", response_model=GoalOut, status_code=201)
def create_goal(data: GoalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(SalesGoal).filter(SalesGoal.month == data.month).first():
        raise HTTPException(409, "Já existe uma meta para este mês.")
    goal = SalesGoal(**data.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _out(db, goal)

@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: int, data: GoalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goal = db.get(SalesGoal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada.")
    if data.month != goal.month and db.query(SalesGoal).filter(SalesGoal.month == data.month).first():
        raise HTTPException(409, "Já existe uma meta para este mês.")
    goal.month = data.month
    goal.target_amount = data.target_amount
    db.commit()
    db.refresh(goal)
    return _out(db, goal)

@router.delete("/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goal = db.get(SalesGoal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada.")
    db.delete(goal)
    db.commit()
    return {"ok": True}
