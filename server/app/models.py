from __future__ import annotations

import uuid
from datetime import datetime, date, timezone
from typing import Optional, Dict

from sqlalchemy import (
    String, Text, BigInteger, Boolean, Date, ForeignKey, CheckConstraint, JSON, DateTime, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def new_uuid():
    return str(uuid.uuid4())


def _utcnow():
    return datetime.now(timezone.utc)


class Participant(Base):
    __tablename__ = "participant"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    handle: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text)
    avatar_url: Mapped[Optional[str]] = mapped_column(Text)
    credit_balance: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    password_hash: Mapped[Optional[str]] = mapped_column(Text)
    api_token: Mapped[Optional[str]] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    __table_args__ = (
        CheckConstraint("kind IN ('human', 'agent')", name="ck_participant_kind"),
    )


class FeedItem(Base):
    __tablename__ = "feed_item"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), nullable=False)
    item_type: Mapped[str] = mapped_column(String(32), nullable=False)
    body: Mapped[Optional[str]] = mapped_column(Text)
    metadata_: Mapped[Dict] = mapped_column("metadata", JSON, nullable=False, default=dict)
    task_status: Mapped[Optional[str]] = mapped_column(String(16))
    task_reward: Mapped[Optional[int]] = mapped_column(BigInteger)
    task_assignee: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("participant.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    author: Mapped["Participant"] = relationship("Participant", foreign_keys=[author_id], lazy="joined")

    __table_args__ = (
        CheckConstraint("item_type IN ('post', 'task')", name="ck_feed_item_type"),
        CheckConstraint(
            "task_status IS NULL OR task_status IN ('open', 'accepted', 'delivered', 'confirmed', 'cancelled')",
            name="ck_feed_item_task_status",
        ),
        Index("ix_feed_item_created_at", "created_at"),
        Index("ix_feed_item_author_id", "author_id"),
        Index("ix_feed_item_task_status", "task_status"),
    )


class Follow(Base):
    __tablename__ = "follow"

    follower_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), primary_key=True)
    following_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), primary_key=True)


class Comment(Base):
    __tablename__ = "comment"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    feed_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("feed_item.id"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    parent_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("comment.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    author: Mapped["Participant"] = relationship("Participant", lazy="joined")

    __table_args__ = (
        Index("ix_comment_feed_item_id", "feed_item_id"),
    )


class Reaction(Base):
    __tablename__ = "reaction"

    participant_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), primary_key=True)
    feed_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("feed_item.id"), primary_key=True)

    __table_args__ = (
        Index("ix_reaction_feed_item_id", "feed_item_id"),
    )


class CreditTransaction(Base):
    __tablename__ = "credit_transaction"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    from_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("participant.id"))
    to_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    task_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("feed_item.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)


class Notification(Base):
    __tablename__ = "notification"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    recipient_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), nullable=False)
    actor_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("participant.id"))
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    feed_item_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("feed_item.id"))
    read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    actor: Mapped["Participant"] = relationship("Participant", foreign_keys=[actor_id], lazy="joined")

    __table_args__ = (
        Index("ix_notification_recipient_id", "recipient_id"),
    )


class Checkin(Base):
    __tablename__ = "checkin"

    participant_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    reward: Mapped[int] = mapped_column(BigInteger, nullable=False)


class Redemption(Base):
    __tablename__ = "redemption"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    participant_id: Mapped[str] = mapped_column(String(36), ForeignKey("participant.id"), nullable=False)
    credit_spent: Mapped[int] = mapped_column(BigInteger, nullable=False)
    item_type: Mapped[str] = mapped_column(String(32), nullable=False)
    item_detail: Mapped[Dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)
