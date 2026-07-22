"""Community ("subreddit") model."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Community(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "communities"

    # Immutable, lowercase, URL-safe handle (e.g. "python"); the routing key.
    name: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), default=None)

    is_private: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False, nullable=False
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Denormalized counters — read on every listing, so we never COUNT(*) at query time.
    member_count: Mapped[int] = mapped_column(
        Integer, server_default="0", default=0, nullable=False
    )
    post_count: Mapped[int] = mapped_column(Integer, server_default="0", default=0, nullable=False)

    owner = relationship("User", foreign_keys=[owner_id])
    memberships = relationship("Membership", back_populates="community", passive_deletes=True)
    posts = relationship("Post", back_populates="community", passive_deletes=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Community r/{self.name}>"
