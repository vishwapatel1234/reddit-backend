"""Community membership repository."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.models.membership import Membership
from app.repositories.base import BaseRepository


class MembershipRepository(BaseRepository[Membership]):
    model = Membership

    async def get(self, user_id: uuid.UUID, community_id: uuid.UUID) -> Membership | None:
        return await self.db.get(Membership, {"user_id": user_id, "community_id": community_id})

    async def roles_for_communities(
        self, user_id: uuid.UUID, community_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, str]:
        """Batch-fetch the user's role in each of `community_ids` (single query)."""
        if not community_ids:
            return {}
        stmt = select(Membership.community_id, Membership.role).where(
            Membership.user_id == user_id,
            Membership.community_id.in_(community_ids),
        )
        rows = (await self.db.execute(stmt)).all()
        return {cid: role.value for cid, role in rows}
