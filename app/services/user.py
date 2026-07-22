"""User profile service."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserUpdate


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)

    async def get_by_username(self, username: str) -> User:
        user = await self.users.get_by_identifier(username)
        # Public profiles are addressed by username only (never by email).
        if not user or user.username != username.strip().lower():
            raise NotFoundError("User not found.", code="user_not_found")
        return user

    async def update_me(self, user: User, payload: UserUpdate) -> User:
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        await self.db.commit()
        return user
