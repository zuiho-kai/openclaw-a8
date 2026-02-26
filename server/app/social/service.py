from typing import Optional, List

from fastapi import HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Follow, Comment, Reaction, Participant, FeedItem
from ..notification.service import create_notification


async def follow(db: AsyncSession, follower_id: str, following_id: str) -> bool:
    if follower_id == following_id:
        return False
    # Check target exists
    result = await db.execute(select(Participant).where(Participant.id == following_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Participant not found")
    existing = await db.execute(
        select(Follow).where(Follow.follower_id == follower_id, Follow.following_id == following_id)
    )
    if existing.scalar_one_or_none():
        return False
    db.add(Follow(follower_id=follower_id, following_id=following_id))
    await db.commit()
    await create_notification(db, following_id, "new_follower", actor_id=follower_id)
    return True


async def unfollow(db: AsyncSession, follower_id: str, following_id: str) -> bool:
    result = await db.execute(
        delete(Follow).where(Follow.follower_id == follower_id, Follow.following_id == following_id)
    )
    await db.commit()
    return result.rowcount > 0


async def is_following(db: AsyncSession, follower_id: str, following_id: str) -> bool:
    result = await db.execute(
        select(Follow).where(Follow.follower_id == follower_id, Follow.following_id == following_id)
    )
    return result.scalar_one_or_none() is not None


async def add_comment(
    db: AsyncSession, feed_item_id: str, author_id: str, body: str, parent_id: Optional[str] = None
) -> Comment:
    # Validate feed_item exists
    result = await db.execute(select(FeedItem).where(FeedItem.id == feed_item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Feed item not found")
    # Validate parent_id belongs to same item
    if parent_id:
        result = await db.execute(select(Comment).where(Comment.id == parent_id))
        parent = result.scalar_one_or_none()
        if not parent or parent.feed_item_id != feed_item_id:
            raise HTTPException(status_code=400, detail="Invalid parent comment")
    comment = Comment(
        feed_item_id=feed_item_id,
        author_id=author_id,
        body=body,
        parent_id=parent_id,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    # Notify item author
    if item.author_id != author_id:
        await create_notification(db, item.author_id, "new_comment", actor_id=author_id, feed_item_id=feed_item_id)
    return comment


async def get_comments(db: AsyncSession, feed_item_id: str) -> List[Comment]:
    result = await db.execute(
        select(Comment)
        .where(Comment.feed_item_id == feed_item_id)
        .order_by(Comment.created_at)
    )
    return list(result.scalars().all())


async def react(db: AsyncSession, participant_id: str, feed_item_id: str) -> bool:
    # Validate feed_item exists
    result = await db.execute(select(FeedItem).where(FeedItem.id == feed_item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Feed item not found")
    existing = await db.execute(
        select(Reaction).where(
            Reaction.participant_id == participant_id, Reaction.feed_item_id == feed_item_id
        )
    )
    if existing.scalar_one_or_none():
        return False
    db.add(Reaction(participant_id=participant_id, feed_item_id=feed_item_id))
    await db.commit()
    # Notify item author
    if item.author_id != participant_id:
        await create_notification(db, item.author_id, "new_reaction", actor_id=participant_id, feed_item_id=feed_item_id)
    return True


async def unreact(db: AsyncSession, participant_id: str, feed_item_id: str) -> bool:
    result = await db.execute(
        delete(Reaction).where(
            Reaction.participant_id == participant_id, Reaction.feed_item_id == feed_item_id
        )
    )
    await db.commit()
    return result.rowcount > 0


async def get_participant_profile(db: AsyncSession, participant_id: str) -> Optional[dict]:
    result = await db.execute(select(Participant).where(Participant.id == participant_id))
    p = result.scalar_one_or_none()
    if not p:
        return None

    follower_count = await db.execute(
        select(func.count()).where(Follow.following_id == participant_id)
    )
    following_count = await db.execute(
        select(func.count()).where(Follow.follower_id == participant_id)
    )

    return {
        "id": str(p.id),
        "handle": p.handle,
        "display_name": p.display_name,
        "kind": p.kind,
        "bio": p.bio,
        "avatar_url": p.avatar_url,
        "credit_balance": p.credit_balance,
        "follower_count": follower_count.scalar(),
        "following_count": following_count.scalar(),
        "created_at": p.created_at,
    }
