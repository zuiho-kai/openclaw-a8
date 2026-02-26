from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import FeedItem, Participant
from ..auth.middleware import get_current_participant
from .models import FeedItemCreate, FeedItemResponse
from . import service

router = APIRouter()


@router.get("/global", response_model=List[FeedItemResponse])
async def global_feed(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await service.get_global_feed(db, limit, offset)


@router.get("/tasks", response_model=List[FeedItemResponse])
async def task_feed(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await service.get_task_feed(db, limit, offset)


@router.get("", response_model=List[FeedItemResponse])
async def home_feed(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    return await service.get_home_feed(db, current.id, limit, offset)
