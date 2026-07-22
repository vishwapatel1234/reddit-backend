"""User repository."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_identifier(self, identifier: str) -> User | None:
        """Look up by username OR email (values are stored normalized/lowercase)."""
        ident = identifier.strip().lower()
        stmt = select(User).where(or_(User.username == ident, User.email == ident))
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def username_exists(self, username: str) -> bool:
        stmt = select(func.count()).select_from(User).where(User.username == username.lower())
        return bool((await self.db.execute(stmt)).scalar_one())

    async def email_exists(self, email: str) -> bool:
        stmt = select(func.count()).select_from(User).where(User.email == email.lower())
        return bool((await self.db.execute(stmt)).scalar_one())
