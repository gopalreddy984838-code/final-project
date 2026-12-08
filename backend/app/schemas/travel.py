from pydantic import BaseModel, Field
from typing import Any

class PlanRequest(BaseModel):
    user_id: str = Field(default="guest", min_length=1, max_length=128)
    query: str = Field(min_length=8, max_length=5000)
    thread_id: str | None = None

class ApprovalRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool
    feedback: str = Field(default="", max_length=3000)

class PlanResponse(BaseModel):
    thread_id: str
    status: str
    result: dict[str, Any]
