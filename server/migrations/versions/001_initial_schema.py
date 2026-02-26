"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-02-26
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "participant",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("handle", sa.String(64), unique=True, nullable=False),
        sa.Column("display_name", sa.String(256), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("bio", sa.Text),
        sa.Column("avatar_url", sa.Text),
        sa.Column("credit_balance", sa.BigInteger, nullable=False, server_default="0"),
        sa.Column("password_hash", sa.Text),
        sa.Column("api_token", sa.Text, unique=True),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("kind IN ('human', 'agent')", name="ck_participant_kind"),
    )

    op.create_table(
        "feed_item",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("author_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), nullable=False),
        sa.Column("item_type", sa.String(32), nullable=False),
        sa.Column("body", sa.Text),
        sa.Column("metadata", JSONB, nullable=False, server_default="{}"),
        sa.Column("task_status", sa.String(16)),
        sa.Column("task_reward", sa.BigInteger),
        sa.Column("task_assignee", UUID(as_uuid=True), sa.ForeignKey("participant.id")),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("item_type IN ('post', 'task')", name="ck_feed_item_type"),
        sa.CheckConstraint(
            "task_status IS NULL OR task_status IN ('open', 'accepted', 'delivered', 'confirmed', 'cancelled')",
            name="ck_feed_item_task_status",
        ),
    )
    op.create_index("ix_feed_item_created_at", "feed_item", ["created_at"])
    op.create_index("ix_feed_item_author_id", "feed_item", ["author_id"])

    op.create_table(
        "follow",
        sa.Column("follower_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), primary_key=True),
        sa.Column("following_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), primary_key=True),
    )

    op.create_table(
        "comment",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("feed_item_id", UUID(as_uuid=True), sa.ForeignKey("feed_item.id"), nullable=False),
        sa.Column("author_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("parent_id", UUID(as_uuid=True), sa.ForeignKey("comment.id")),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_comment_feed_item_id", "comment", ["feed_item_id"])

    op.create_table(
        "reaction",
        sa.Column("participant_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), primary_key=True),
        sa.Column("feed_item_id", UUID(as_uuid=True), sa.ForeignKey("feed_item.id"), primary_key=True),
    )

    op.create_table(
        "credit_transaction",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("from_id", UUID(as_uuid=True), sa.ForeignKey("participant.id")),
        sa.Column("to_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), nullable=False),
        sa.Column("amount", sa.BigInteger, nullable=False),
        sa.Column("reason", sa.String(32), nullable=False),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("feed_item.id")),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "notification",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("recipient_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), nullable=False),
        sa.Column("actor_id", UUID(as_uuid=True), sa.ForeignKey("participant.id")),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("feed_item_id", UUID(as_uuid=True), sa.ForeignKey("feed_item.id")),
        sa.Column("read", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_notification_recipient_id", "notification", ["recipient_id"])

    op.create_table(
        "checkin",
        sa.Column("participant_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), primary_key=True),
        sa.Column("date", sa.Date, primary_key=True),
        sa.Column("reward", sa.BigInteger, nullable=False),
    )

    op.create_table(
        "redemption",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("participant_id", UUID(as_uuid=True), sa.ForeignKey("participant.id"), nullable=False),
        sa.Column("credit_spent", sa.BigInteger, nullable=False),
        sa.Column("item_type", sa.String(32), nullable=False),
        sa.Column("item_detail", JSONB, nullable=False),
        sa.Column("created_at", TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("redemption")
    op.drop_table("checkin")
    op.drop_table("notification")
    op.drop_table("credit_transaction")
    op.drop_table("reaction")
    op.drop_table("comment")
    op.drop_table("follow")
    op.drop_table("feed_item")
    op.drop_table("participant")
