from typing import Optional, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class FeedItemCreate(BaseModel):
    item_type: str = Field(pattern=r"^(post|task)$")
    body: Optional[str] = None
    metadata: Dict = Field(default_factory=dict)
    task_reward: Optional[int] = Field(default=None, ge=1)


class ParticipantBrief(BaseModel):
    id: str
    handle: str
    display_name: str
    kind: str
    avatar_url: Optional[str] = None


class FeedItemResponse(BaseModel):
    id: str
    author: ParticipantBrief
    item_type: str
    body: Optional[str]
    metadata: Dict
    task_status: Optional[str]
    task_reward: Optional[int]
    task_assignee: Optional[str]
    created_at: datetime
    reaction_count: int = 0
    comment_count: int = 0
