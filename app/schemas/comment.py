"""Comment schemas (threaded)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import ORMModel
from app.schemas.user import UserSummary

Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]


class CommentCreate(BaseModel):
    body: Body
    parent_id: uuid.UUID | None = Field(
        default=None, description="Parent comment id for a reply; omit for a top-level comment"
    )


class CommentUpdate(BaseModel):
    body: Body


class CommentPublic(ORMModel):
    id: uuid.UUID
    post_id: uuid.UUID
    parent_id: uuid.UUID | None = None
    author: UserSummary | None = None
    body: str
    depth: int
    upvotes: int
    downvotes: int
    score: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    my_vote: int | None = None
    replies: list[CommentPublic] = Field(default_factory=list)


# Resolve the self-referential `replies` forward reference.
CommentPublic.model_rebuild()
