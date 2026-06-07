"""Build job Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class BuildStepOut(BaseModel):
    id: str
    name: str
    display_name: str
    status: str
    order: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    log: Optional[str] = None
    error_message: Optional[str] = None


class BuildJobOut(BaseModel):
    id: str
    agent_id: str
    status: str
    triggered_by: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    steps: list[BuildStepOut] = []


class BuildJobListResponse(BaseModel):
    success: bool = True
    data: list[BuildJobOut]
