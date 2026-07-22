"""Vote repository, including batched lookups used to annotate feeds."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.models.vote import Vote
from app.repositories.base import BaseRepository


class VoteRepository(BaseRepository[Vote]):
    model = Vote

    async def get_for_post(self, user_id: uuid.UUID, post_id: uuid.UUID) -> Vote | None:
        stmt = select(Vote).where(Vote.user_id == user_id, Vote.post_id == post_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_for_comment(self, user_id: uuid.UUID, comment_id: uuid.UUID) -> Vote | None:
        stmt = select(Vote).where(Vote.user_id == user_id, Vote.comment_id == comment_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def votes_for_posts(
        self, user_id: uuid.UUID, post_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        """Map post_id -> vote value for one user across many posts (single query)."""
        if not post_ids:
            return {}
        stmt = select(Vote.post_id, Vote.value).where(
            Vote.user_id == user_id, Vote.post_id.in_(post_ids)
        )
        return dict((await self.db.execute(stmt)).all())

    async def votes_for_comments(
        self, user_id: uuid.UUID, comment_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        if not comment_ids:
            return {}
        stmt = select(Vote.comment_id, Vote.value).where(
            Vote.user_id == user_id, Vote.comment_id.in_(comment_ids)
        )
        return dict((await self.db.execute(stmt)).all())
