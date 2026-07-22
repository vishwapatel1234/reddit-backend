"""Community membership: association between a user and a community, with a role."""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class MembershipRole(enum.StrEnum):
    member = "member"
    moderator = "moderator"
    owner = "owner"


class Membership(TimestampMixin, Base):
    __tablename__ = "memberships"

    # Composite primary key models the many-to-many uniqueness directly — a user
    # can belong to a community exactly once, enforced by the PK (no extra index).
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    community_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("communities.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    role: Mapped[MembershipRole] = mapped_column(
        SAEnum(MembershipRole, name="membership_role"),
        server_default=MembershipRole.member.value,
        default=MembershipRole.member,
        nullable=False,
    )

    user = relationship("User", back_populates="memberships")
    community = relationship("Community", back_populates="memberships")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Membership user={self.user_id} community={self.community_id} role={self.role}>"
