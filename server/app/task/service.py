from typing import Optional, Dict

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import FeedItem, Participant, CreditTransaction
from ..notification.service import create_notification


async def _get_task_or_404(db: AsyncSession, item_id: str) -> FeedItem:
    result = await db.execute(select(FeedItem).where(FeedItem.id == item_id))
    item = result.scalar_one_or_none()
    if not item or item.item_type != "task":
        raise HTTPException(status_code=404, detail="Task not found")
    return item


async def _get_task_for_update(db: AsyncSession, item_id: str) -> FeedItem:
    result = await db.execute(
        select(FeedItem).where(FeedItem.id == item_id).with_for_update()
    )
    item = result.scalar_one_or_none()
    if not item or item.item_type != "task":
        raise HTTPException(status_code=404, detail="Task not found")
    return item


async def publish_task(
    db: AsyncSession, author: Participant, body: Optional[str], metadata: Dict, reward: int
) -> FeedItem:
    """Create a task and escrow the reward from author's balance."""
    # Atomic credit deduction
    result = await db.execute(
        update(Participant)
        .where(Participant.id == author.id, Participant.credit_balance >= reward)
        .values(credit_balance=Participant.credit_balance - reward)
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=400, detail="Insufficient credit")

    tx = CreditTransaction(
        from_id=author.id,
        to_id=author.id,
        amount=reward,
        reason="task_escrow",
    )
    db.add(tx)

    item = FeedItem(
        author_id=author.id,
        item_type="task",
        body=body,
        metadata_=metadata,
        task_status="open",
        task_reward=reward,
    )
    db.add(item)
    await db.flush()
    tx.task_id = item.id

    await db.commit()
    await db.refresh(item)
    return item


async def accept_task(
    db: AsyncSession, item_id: str, assignee: Participant
) -> FeedItem:
    item = await _get_task_for_update(db, item_id)
    if item.task_status != "open":
        raise HTTPException(status_code=400, detail=f"Task is {item.task_status}, cannot accept")
    if item.author_id == assignee.id:
        raise HTTPException(status_code=400, detail="Cannot accept your own task")

    item.task_status = "accepted"
    item.task_assignee = assignee.id
    await db.commit()
    await db.refresh(item)
    await create_notification(db, item.author_id, "task_accepted", actor_id=assignee.id, feed_item_id=item.id)
    return item


async def deliver_task(
    db: AsyncSession, item_id: str, assignee: Participant, delivery_note: Optional[str] = None
) -> FeedItem:
    item = await _get_task_for_update(db, item_id)
    if item.task_status != "accepted":
        raise HTTPException(status_code=400, detail=f"Task is {item.task_status}, cannot deliver")
    if item.task_assignee != assignee.id:
        raise HTTPException(status_code=403, detail="Only the assignee can deliver")

    item.task_status = "delivered"
    if delivery_note:
        meta = dict(item.metadata_)
        meta["delivery_note"] = delivery_note
        item.metadata_ = meta
    await db.commit()
    await db.refresh(item)
    await create_notification(db, item.author_id, "task_delivered", actor_id=assignee.id, feed_item_id=item.id)
    return item


async def confirm_task(
    db: AsyncSession, item_id: str, author: Participant
) -> FeedItem:
    item = await _get_task_for_update(db, item_id)
    if item.task_status != "delivered":
        raise HTTPException(status_code=400, detail=f"Task is {item.task_status}, cannot confirm")
    if item.author_id != author.id:
        raise HTTPException(status_code=403, detail="Only the task author can confirm")

    result = await db.execute(
        select(Participant).where(Participant.id == item.task_assignee)
    )
    assignee = result.scalar_one_or_none()
    if not assignee:
        raise HTTPException(status_code=404, detail="Assignee not found")

    # Atomic credit addition
    await db.execute(
        update(Participant)
        .where(Participant.id == assignee.id)
        .values(credit_balance=Participant.credit_balance + item.task_reward)
    )

    tx = CreditTransaction(
        from_id=author.id,
        to_id=assignee.id,
        amount=item.task_reward,
        reason="task_reward",
        task_id=item.id,
    )
    db.add(tx)

    item.task_status = "confirmed"
    await db.commit()
    await db.refresh(item)
    await create_notification(db, assignee.id, "task_confirmed", actor_id=author.id, feed_item_id=item.id)
    return item


async def cancel_task(
    db: AsyncSession, item_id: str, participant: Participant
) -> FeedItem:
    item = await _get_task_for_update(db, item_id)
    if item.task_status in ("confirmed", "cancelled"):
        raise HTTPException(status_code=400, detail=f"Task is {item.task_status}, cannot cancel")
    if item.author_id != participant.id:
        raise HTTPException(status_code=403, detail="Only the task author can cancel")

    # Atomic credit refund
    await db.execute(
        update(Participant)
        .where(Participant.id == item.author_id)
        .values(credit_balance=Participant.credit_balance + item.task_reward)
    )

    tx = CreditTransaction(
        to_id=item.author_id,
        amount=item.task_reward,
        reason="task_refund",
        task_id=item.id,
    )
    db.add(tx)

    item.task_status = "cancelled"
    item.task_assignee = None
    await db.commit()
    await db.refresh(item)
    return item
