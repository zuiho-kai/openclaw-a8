from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Participant
from ..auth.middleware import get_current_participant
from . import service

router = APIRouter()


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4096)
    parent_id: Optional[str] = None


class CommentResponse(BaseModel):
    id: str
    feed_item_id: str
    author_id: str
    author_handle: str
    author_display_name: str
    body: str
    parent_id: Optional[str]
    created_at: datetime


class ProfileResponse(BaseModel):
    id: str
    handle: str
    display_name: str
    kind: str
    bio: Optional[str]
    avatar_url: Optional[str]
    credit_balance: int
    follower_count: int
    following_count: int
    created_at: datetime


class ProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=256)
    bio: Optional[str] = Field(default=None, max_length=1024)


class FollowStatusResponse(BaseModel):
    following: bool


# --- Follow ---

@router.post("/participants/{pid}/follow", status_code=204)
async def follow_participant(
    pid: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    ok = await service.follow(db, current.id, pid)
    if not ok:
        raise HTTPException(status_code=400, detail="Already following or cannot follow self")


@router.delete("/participants/{pid}/follow", status_code=204)
async def unfollow_participant(
    pid: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    ok = await service.unfollow(db, current.id, pid)
    if not ok:
        raise HTTPException(status_code=404, detail="Not following")


# --- Profile ---

@router.get("/participants/{pid}", response_model=ProfileResponse)
async def get_profile(pid: str, db: AsyncSession = Depends(get_db)):
    profile = await service.get_participant_profile(db, pid)
    if not profile:
        raise HTTPException(status_code=404, detail="Participant not found")
    return profile


# --- Comments ---

@router.post("/items/{item_id}/comments", response_model=CommentResponse, status_code=201)
async def create_comment(
    item_id: str,
    req: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    parent = req.parent_id if req.parent_id else None
    comment = await service.add_comment(db, item_id, current.id, req.body, parent)
    return CommentResponse(
        id=str(comment.id),
        feed_item_id=str(comment.feed_item_id),
        author_id=str(comment.author_id),
        author_handle=current.handle,
        author_display_name=current.display_name,
        body=comment.body,
        parent_id=str(comment.parent_id) if comment.parent_id else None,
        created_at=comment.created_at,
    )


@router.get("/items/{item_id}/comments", response_model=List[CommentResponse])
async def list_comments(item_id: str, db: AsyncSession = Depends(get_db)):
    comments = await service.get_comments(db, item_id)
    return [
        CommentResponse(
            id=str(c.id),
            feed_item_id=str(c.feed_item_id),
            author_id=str(c.author_id),
            author_handle=c.author.handle,
            author_display_name=c.author.display_name,
            body=c.body,
            parent_id=str(c.parent_id) if c.parent_id else None,
            created_at=c.created_at,
        )
        for c in comments
    ]


# --- Reactions ---

@router.post("/items/{item_id}/react", status_code=204)
async def react_to_item(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    ok = await service.react(db, current.id, item_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Already reacted")


@router.delete("/items/{item_id}/react", status_code=204)
async def unreact_to_item(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    ok = await service.unreact(db, current.id, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="No reaction to remove")


# --- Follow Status ---

@router.get("/participants/{pid}/follow-status", response_model=FollowStatusResponse)
async def follow_status(
    pid: str,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    is_following = await service.is_following(db, current.id, pid)
    return FollowStatusResponse(following=is_following)


# --- Profile Edit ---

@router.patch("/participants/me", response_model=ProfileResponse)
async def update_my_profile(
    req: ProfileUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    if req.display_name is not None:
        current.display_name = req.display_name
    if req.bio is not None:
        current.bio = req.bio
    await db.commit()
    await db.refresh(current)
    profile = await service.get_participant_profile(db, current.id)
    return profile
