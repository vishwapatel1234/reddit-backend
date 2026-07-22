"""Vote model — a user's +1/-1 on exactly one post OR one comment."""

from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Vote(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "votes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    post_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("posts.id", ondelete="CASCADE"),
        default=None,
    )
    comment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("comments.id", ondelete="CASCADE"),
        default=None,
    )

    value: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # +1 or -1

    __table_args__ = (
        CheckConstraint("value IN (-1, 1)", name="value_range"),
        # Exactly one target (post XOR comment).
        CheckConstraint(
            "(post_id IS NOT NULL) <> (comment_id IS NOT NULL)",
            name="single_target",
        ),
        # One vote per user per target, enforced at the database via partial
        # unique indexes (each only applies to the relevant target kind).
        Index(
            "uq_votes_user_post",
            "user_id",
            "post_id",
            unique=True,
            postgresql_where=text("post_id IS NOT NULL"),
        ),
        Index(
            "uq_votes_user_comment",
            "user_id",
            "comment_id",
            unique=True,
            postgresql_where=text("comment_id IS NOT NULL"),
        ),
    )

    user = relationship("User", back_populates="votes")

    def __repr__(self) -> str:  # pragma: no cover
        target = self.post_id or self.comment_id
        return f"<Vote user={self.user_id} target={target} value={self.value}>"
