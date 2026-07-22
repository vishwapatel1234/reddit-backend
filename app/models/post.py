"""Post model — a text or link submission inside a community."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Post(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "posts"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str | None] = mapped_column(Text, default=None)  # text posts
    url: Mapped[str | None] = mapped_column(String(2048), default=None)  # link posts

    community_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("communities.id", ondelete="CASCADE"),
        nullable=False,
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Denormalized vote tally. `score = upvotes - downvotes` is stored so feeds
    # sort by an indexed column rather than recomputing per request.
    upvotes: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)
    downvotes: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)
    score: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)
    comment_count: Mapped[int] = mapped_column(
        Integer, server_default="0", default=0, nullable=False
    )

    # Precomputed Reddit "hot" rank; refreshed on every vote so the hot feed is a
    # single indexed ORDER BY (see app.core.ranking.hot_score).
    hot_score: Mapped[float] = mapped_column(Float, server_default="0", default=0.0, nullable=False)

    is_locked: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False, nullable=False
    )
    is_pinned: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False, nullable=False
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False, nullable=False
    )

    author = relationship("User", back_populates="posts")
    community = relationship("Community", back_populates="posts")
    comments = relationship("Comment", back_populates="post", passive_deletes=True)

    __table_args__ = (
        # Keyset-pagination indexes: each carries `id` as a stable tiebreaker so
        # (sort_key, id) cursors seek directly instead of OFFSET-scanning.
        Index("ix_posts_new", "created_at", "id"),
        Index("ix_posts_top", "score", "id"),
        Index("ix_posts_hot", "hot_score", "id"),
        # Community feeds filter by community then sort by recency.
        Index("ix_posts_community_new", "community_id", "created_at", "id"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Post {self.id} {self.title[:30]!r}>"
