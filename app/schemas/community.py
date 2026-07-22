"""Community schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import ORMModel

CommunityName = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_]{3,32}$")
]


class CommunityCreate(BaseModel):
    name: CommunityName = Field(description="Unique handle, e.g. 'python' (immutable)")
    display_name: str = Field(min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=500)
    is_private: bool = False


class CommunityUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=500)
    is_private: bool | None = None


class CommunitySummary(ORMModel):
    id: uuid.UUID
    name: str
    display_name: str


class CommunityPublic(ORMModel):
    id: uuid.UUID
    name: str
    display_name: str
    description: str | None = None
    is_private: bool
    member_count: int
    post_count: int
    owner_id: uuid.UUID
    created_at: datetime
    # Populated for authenticated requests: the caller's membership role, else None.
    viewer_role: str | None = None
