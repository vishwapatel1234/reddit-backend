"""Community repository."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select, tuple_

from app.models.community import Community
from app.repositories.base import BaseRepository
from app.utils.pagination import decode_cursor, encode_cursor


class CommunityRepository(BaseRepository[Community]):
    model = Community

    async def get_by_id(self, community_id: uuid.UUID) -> Community | None:
        return await self.db.get(Community, community_id)

    async def get_by_name(self, name: str) -> Community | None:
        stmt = select(Community).where(Community.name == name.lower())
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def name_exists(self, name: str) -> bool:
        stmt = select(Community.id).where(Community.name == name.lower())
        return (await self.db.execute(stmt)).first() is not None

    async def list(
        self,
        *,
        limit: int,
        cursor: str | None = None,
        search: str | None = None,
    ) -> tuple[Sequence[Community], str | None, bool]:
        """List communities newest-first with keyset pagination."""
        stmt = select(Community)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(Community.name.ilike(pattern) | Community.display_name.ilike(pattern))
        if cursor:
            raw_key, last_id = decode_cursor(cursor)
            key = datetime.fromisoformat(raw_key)
            stmt = stmt.where(
                tuple_(Community.created_at, Community.id) < tuple_(key, uuid.UUID(last_id))
            )
        stmt = stmt.order_by(Community.created_at.desc(), Community.id.desc()).limit(limit + 1)

        rows = list((await self.db.execute(stmt)).scalars().all())
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = encode_cursor(rows[-1].created_at, rows[-1].id) if has_more and rows else None
        return rows, next_cursor, has_more
