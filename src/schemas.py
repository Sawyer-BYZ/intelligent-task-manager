from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime

Status = Literal["pending", "in_progress", "completed"]
Priority = Literal["low", "medium", "high"]

class TaskBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    status: Status = "pending"
    priority: Priority = "medium"
    tags: Optional[List[str]] = None
    due_at: Optional[datetime] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    status: Optional[Status] = None
    priority: Optional[Priority] = None
    tags: Optional[List[str]] = None
    due_at: Optional[datetime] = None

class TaskOut(TaskBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class NLTaskIn(BaseModel):
    text: str = Field(..., min_length=1)