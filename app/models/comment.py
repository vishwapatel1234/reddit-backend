"""Comment model — threaded (self-referential) comments on a post.

Threading uses an adjacency list (`parent_id`) plus a cached `depth`. A post's
comments are fetched in one indexed query and assembled into a tree in O(n) in
the service layer, avoiding recursive SQL on the read path.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Comment(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "comments"

    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("comments.id", ondelete="CASCADE"),
        index=True,
        default=None,
    )

    body: Mapped[str] = mapped_column(Text, nullable=False)
    depth: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)

    upvotes: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)
    downvotes: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)
    score: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)

    is_deleted: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False, nullable=False
    )

    author = relationship("User", back_populates="comments")
    post = relationship("Post", back_populates="comments")
    # Self-referential: children of this comment.
    replies = relationship(
        "Comment",
        back_populates="parent",
        passive_deletes=True,
    )
    parent = relationship("Comment", back_populates="replies", remote_side="Comment.id")

    __table_args__ = (
        # Fetch a whole thread ordered for stable tree assembly in one seek.
        Index("ix_comments_post_created", "post_id", "created_at", "id"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Comment {self.id} post={self.post_id}>"
