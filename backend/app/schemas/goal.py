from pydantic import BaseModel, ConfigDict, Field

class GoalCreate(BaseModel):
    month: str = Field(pattern=r'^\d{4}-(0[1-9]|1[0-2])$')
    target_amount: float = Field(gt=0)

class GoalOut(GoalCreate):
    id: int
    achieved: float = 0
    model_config = ConfigDict(from_attributes=True)
