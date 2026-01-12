from pydantic import BaseModel, Field
from typing import Any, Optional, Dict, Literal

TaskStatus = Literal["PENDING", "RUNNING", "SUCCESS", "FAILED", "DEAD"]

class TaskCreate(BaseModel):
    type: str = Field(..., min_length=1, max_length=64)
    payload: Dict[str, Any] = Field(default_factory=dict)
    max_attempts: int = Field(default=5, ge=1, le=10)
    timeout_ms: int = Field(default=30_000, ge=100, le=300_000)

class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    attempts: int
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
