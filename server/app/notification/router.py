from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Participant
from ..auth.middleware import get_current_participant
from . import service

router = APIRouter()


class NotificationResponse(BaseModel):
    id: str
    kind: str
    actor_id: Optional[str]
    actor_handle: Optional[str] = None
    actor_display_name: Optional[str] = None
    feed_item_id: Optional[str]
    read: bool
    created_at: datetime


class MarkReadRequest(BaseModel):
    notification_ids: Optional[List[str]] = None


@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    notifs = await service.get_notifications(db, current.id, limit, offset)
    return [
        NotificationResponse(
            id=str(n.id),
            kind=n.kind,
            actor_id=str(n.actor_id) if n.actor_id else None,
            actor_handle=n.actor.handle if n.actor else None,
            actor_display_name=n.actor.display_name if n.actor else None,
            feed_item_id=str(n.feed_item_id) if n.feed_item_id else None,
            read=n.read,
            created_at=n.created_at,
        )
        for n in notifs
    ]


@router.post("/read", status_code=204)
async def mark_notifications_read(
    req: MarkReadRequest,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    ids = list(req.notification_ids) if req.notification_ids else None
    await service.mark_read(db, current.id, ids)
