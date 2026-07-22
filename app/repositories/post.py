"""Post repository, including the keyset-paginated feed query."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Any, Literal

from sqlalchemy import select, tuple_
from sqlalchemy.orm import selectinload

from app.models.post import Post
from app.repositories.base import BaseRepository
from app.utils.pagination import decode_cursor, encode_cursor

FeedSort = Literal["hot", "new", "top"]

# Each sort maps to an indexed column; `id` is always the tiebreaker.
_SORT_COLUMN = {
    "hot": Post.hot_score,
    "new": Post.created_at,
    "top": Post.score,
}


def _coerce_key(sort: FeedSort, raw: Any) -> Any:
    if sort == "new":
        return datetime.fromisoformat(raw)
    if sort == "top":
        return int(raw)
    return float(raw)


class PostRepository(BaseRepository[Post]):
    model = Post

    async def get_by_id(self, post_id: uuid.UUID) -> Post | None:
        return await self.db.get(Post, post_id)

    async def get_with_relations(self, post_id: uuid.UUID) -> Post | None:
        stmt = (
            select(Post)
            .options(selectinload(Post.author), selectinload(Post.community))
            .where(Post.id == post_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_feed(
        self,
        *,
        sort: FeedSort,
        limit: int,
        cursor: str | None = None,
        community_id: uuid.UUID | None = None,
        author_id: uuid.UUID | None = None,
        include_deleted: bool = False,
    ) -> tuple[Sequence[Post], str | None, bool]:
        """Return one page of posts ordered by `sort`, with an author/community eager-load.

        Fetches ``limit + 1`` rows to detect whether a further page exists without
        a second COUNT query.
        """
        column = _SORT_COLUMN[sort]
        stmt = select(Post).options(selectinload(Post.author), selectinload(Post.community))
        if not include_deleted:
            stmt = stmt.where(Post.is_deleted.is_(False))
        if community_id is not None:
            stmt = stmt.where(Post.community_id == community_id)
        if author_id is not None:
            stmt = stmt.where(Post.author_id == author_id)
        if cursor:
            raw_key, last_id = decode_cursor(cursor)
            key = _coerce_key(sort, raw_key)
            stmt = stmt.where(tuple_(column, Post.id) < tuple_(key, uuid.UUID(last_id)))

        stmt = stmt.order_by(column.desc(), Post.id.desc()).limit(limit + 1)

        rows = list((await self.db.execute(stmt)).scalars().all())
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = (
            encode_cursor(getattr(rows[-1], column.key), rows[-1].id) if has_more and rows else None
        )
        return rows, next_cursor, has_more
