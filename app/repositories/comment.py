"""Comment repository."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.repositories.base import BaseRepository


class CommentRepository(BaseRepository[Comment]):
    model = Comment

    async def get_by_id(self, comment_id: uuid.UUID) -> Comment | None:
        return await self.db.get(Comment, comment_id)

    async def get_with_author(self, comment_id: uuid.UUID) -> Comment | None:
        stmt = select(Comment).options(selectinload(Comment.author)).where(Comment.id == comment_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_for_post(self, post_id: uuid.UUID) -> Sequence[Comment]:
        """All comments on a post (including soft-deleted, so their replies stay
        reachable), authors eager-loaded, ordered for deterministic tree assembly."""
        stmt = (
            select(Comment)
            .options(selectinload(Comment.author))
            .where(Comment.post_id == post_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())
