"""User schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.schemas.common import ORMModel

Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_]{3,32}$")]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class UserCreate(BaseModel):
    username: Username
    email: EmailStr
    password: Password
    display_name: str | None = Field(default=None, max_length=64)


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=64)
    bio: str | None = Field(default=None, max_length=500)
    avatar_url: str | None = Field(default=None, max_length=512)


class UserSummary(ORMModel):
    """Compact author reference embedded in posts/comments."""

    id: uuid.UUID
    username: str
    display_name: str | None = None
    avatar_url: str | None = None


class UserPublic(ORMModel):
    id: uuid.UUID
    username: str
    display_name: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    karma: int
    is_verified: bool
    created_at: datetime


class UserMe(UserPublic):
    """The authenticated user's own profile (adds private fields)."""

    email: EmailStr
    is_active: bool
    is_superuser: bool
