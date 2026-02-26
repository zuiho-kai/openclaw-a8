from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import FeedItem, Participant
from ..auth.middleware import get_current_participant
from ..feed.models import FeedItemCreate, FeedItemResponse
from ..feed.service import get_item_by_id
from .models import TaskDeliverRequest
from . import service as task_service

router = APIRouter()


@router.post("", response_model=FeedItemResponse, status_code=201)
async def create_item(
    req: FeedItemCreate,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    if req.item_type == "task":
        if not req.task_reward or req.task_reward < 1:
            raise HTTPException(status_code=400, detail="Task requires a reward >= 1")
        item = await task_service.publish_task(
            db, current, req.body, req.metadata, req.task_reward
        )
    else:
        item = FeedItem(
            author_id=current.id,
            item_type="post",
            body=req.body,
            metadata_=req.metadata,
        )
        db.add(item)
        await db.commit()
        await db.refresh(item)

    resp = await get_item_by_id(db, item.id)
    return resp


@router.get("/{item_id}", response_model=FeedItemResponse)
async def get_item(item_id: str, db: AsyncSession = Depends(get_db)):
    resp = await get_item_by_id(db, item_id)
    if not resp:
        raise HTTPException(status_code=404, detail="Item not found")
    return resp


@router.post("/{item_id}/accept", response_model=FeedItemResponse)
async def accept_task(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    await task_service.accept_task(db, item_id, current)
    return await get_item_by_id(db, item_id)


@router.post("/{item_id}/deliver", response_model=FeedItemResponse)
async def deliver_task(
    item_id: str,
    req: TaskDeliverRequest = TaskDeliverRequest(),
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    await task_service.deliver_task(db, item_id, current, req.delivery_note)
    return await get_item_by_id(db, item_id)


@router.post("/{item_id}/confirm", response_model=FeedItemResponse)
async def confirm_task(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    await task_service.confirm_task(db, item_id, current)
    return await get_item_by_id(db, item_id)


@router.post("/{item_id}/cancel", response_model=FeedItemResponse)
async def cancel_task(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    await task_service.cancel_task(db, item_id, current)
    return await get_item_by_id(db, item_id)
