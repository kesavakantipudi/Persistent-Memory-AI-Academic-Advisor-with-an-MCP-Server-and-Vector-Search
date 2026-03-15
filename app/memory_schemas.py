from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field


class Conversation(BaseModel):
    user_id: str
    turn_id: int
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserPreferences(BaseModel):
    user_id: str
    preferences: Dict[str, Any]


class Milestone(BaseModel):
    user_id: str
    milestone_id: str
    description: str
    status: str
    date_achieved: Optional[datetime] = None


class MemoryWriteRequest(BaseModel):
    memory_type: Literal["conversation", "preference", "milestone"]
    data: Dict[str, Any]


class MemoryReadRequest(BaseModel):
    user_id: str
    query_type: Literal["last_n_turns", "preferences", "milestones"]
    params: Dict[str, Any] = Field(default_factory=dict)


class MemoryRetrieveByContextRequest(BaseModel):
    user_id: str
    query_text: str
    top_k: int = 3
