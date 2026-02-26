from typing import Optional, List

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Notification, Participant
from ..ws.handler import push_to


async def create_notification(
    db: AsyncSession,
    recipient_id: str,
    kind: str,
    actor_id: Optional[str] = None,
    feed_item_id: Optional[str] = None,
) -> Notification:
    notif = Notification(
        recipient_id=recipient_id,
        actor_id=actor_id,
        kind=kind,
        feed_item_id=feed_item_id,
    )
    db.add(notif)
    await db.commit()
    await db.refresh(notif)

    # Push via WebSocket (best-effort)
    actor_name = None
    if actor_id:
        result = await db.execute(select(Participant).where(Participant.id == actor_id))
        actor = result.scalar_one_or_none()
        if actor:
            actor_name = actor.display_name

    await push_to(str(recipient_id), {
        "type": "notification",
        "id": str(notif.id),
        "kind": kind,
        "actor": actor_name,
        "feed_item_id": str(feed_item_id) if feed_item_id else None,
    })

    return notif


async def get_notifications(
    db: AsyncSession, recipient_id: str, limit: int = 50, offset: int = 0
) -> List[Notification]:
    result = await db.execute(
        select(Notification)
        .where(Notification.recipient_id == recipient_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def mark_read(db: AsyncSession, recipient_id: str, notification_ids: Optional[List[str]] = None):
    stmt = update(Notification).where(Notification.recipient_id == recipient_id, Notification.read == False)
    if notification_ids:
        stmt = stmt.where(Notification.id.in_(notification_ids))
    stmt = stmt.values(read=True)
    await db.execute(stmt)
    await db.commit()
