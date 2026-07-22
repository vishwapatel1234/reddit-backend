"""Post schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.common import ORMModel
from app.schemas.community import CommunitySummary
from app.schemas.user import UserSummary

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class PostCreate(BaseModel):
    title: Title
    body: str | None = Field(default=None, max_length=40000)
    url: str | None = Field(default=None, max_length=2048)

    @model_validator(mode="after")
    def _require_content(self) -> PostCreate:
        if not self.body and not self.url:
            raise ValueError("a post must have either a body or a url")
        return self


class PostUpdate(BaseModel):
    title: Title | None = None
    body: str | None = Field(default=None, max_length=40000)


class PostModerate(BaseModel):
    """Moderator-only state changes."""

    is_locked: bool | None = None
    is_pinned: bool | None = None


class PostPublic(ORMModel):
    id: uuid.UUID
    title: str
    body: str | None = None
    url: str | None = None
    community: CommunitySummary
    author: UserSummary | None = None
    upvotes: int
    downvotes: int
    score: int
    comment_count: int
    is_locked: bool
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    # The requesting user's vote on this post: -1, 0, or 1 (0 / None = no vote).
    my_vote: int | None = None
