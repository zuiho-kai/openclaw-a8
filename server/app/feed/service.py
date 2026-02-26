from typing import List

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import FeedItem, Participant, Follow, Reaction, Comment
from .models import FeedItemResponse, ParticipantBrief


def _reaction_subquery():
    return (
        select(func.count())
        .where(Reaction.feed_item_id == FeedItem.id)
        .correlate(FeedItem)
        .scalar_subquery()
    )


def _comment_subquery():
    return (
        select(func.count())
        .where(Comment.feed_item_id == FeedItem.id)
        .correlate(FeedItem)
        .scalar_subquery()
    )


def _to_response(item: FeedItem, reaction_count: int = 0, comment_count: int = 0) -> FeedItemResponse:
    author = item.author
    return FeedItemResponse(
        id=str(item.id),
        author=ParticipantBrief(
            id=str(author.id),
            handle=author.handle,
            display_name=author.display_name,
            kind=author.kind,
            avatar_url=author.avatar_url,
        ),
        item_type=item.item_type,
        body=item.body,
        metadata=item.metadata_,
        task_status=item.task_status,
        task_reward=item.task_reward,
        task_assignee=str(item.task_assignee) if item.task_assignee else None,
        created_at=item.created_at,
        reaction_count=reaction_count,
        comment_count=comment_count,
    )


async def get_global_feed(
    db: AsyncSession, limit: int = 20, offset: int = 0
) -> List[FeedItemResponse]:
    rc = _reaction_subquery()
    cc = _comment_subquery()

    query = (
        select(FeedItem, rc.label("rc"), cc.label("cc"))
        .order_by(desc(FeedItem.created_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    rows = result.all()
    return [_to_response(row[0], row[1], row[2]) for row in rows]


async def get_home_feed(
    db: AsyncSession, participant_id: str, limit: int = 20, offset: int = 0
) -> List[FeedItemResponse]:
    following_ids = select(Follow.following_id).where(Follow.follower_id == participant_id)

    rc = _reaction_subquery()
    cc = _comment_subquery()

    query = (
        select(FeedItem, rc.label("rc"), cc.label("cc"))
        .where(FeedItem.author_id.in_(following_ids))
        .order_by(desc(FeedItem.created_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    rows = result.all()
    return [_to_response(row[0], row[1], row[2]) for row in rows]


async def get_task_feed(
    db: AsyncSession, limit: int = 20, offset: int = 0
) -> List[FeedItemResponse]:
    rc = _reaction_subquery()
    cc = _comment_subquery()

    query = (
        select(FeedItem, rc.label("rc"), cc.label("cc"))
        .where(FeedItem.item_type == "task", FeedItem.task_status == "open")
        .order_by(desc(FeedItem.created_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    rows = result.all()
    return [_to_response(row[0], row[1], row[2]) for row in rows]


async def get_item_by_id(db: AsyncSession, item_id: str) -> "FeedItemResponse | None":
    rc = _reaction_subquery()
    cc = _comment_subquery()

    query = select(FeedItem, rc.label("rc"), cc.label("cc")).where(FeedItem.id == item_id)
    result = await db.execute(query)
    row = result.one_or_none()
    if not row:
        return None
    return _to_response(row[0], row[1], row[2])
