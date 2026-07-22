"""Authentication: registration, credential verification, and token issuance."""

from __future__ import annotations

import uuid

from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest
from app.schemas.token import Token
from app.schemas.user import UserCreate


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)

    async def register(self, payload: UserCreate) -> User:
        username = payload.username.lower()
        email = payload.email.lower()

        if await self.users.username_exists(username):
            raise ConflictError("Username is already taken.", code="username_taken")
        if await self.users.email_exists(email):
            raise ConflictError("Email is already registered.", code="email_taken")

        user = User(
            username=username,
            email=email,
            hashed_password=hash_password(payload.password),
            display_name=payload.display_name or None,
        )
        self.users.add(user)
        await self.db.commit()
        return user

    async def authenticate(self, credentials: LoginRequest) -> User:
        user = await self.users.get_by_identifier(credentials.username_or_email)
        # Always run verify to keep timing roughly constant whether or not the
        # user exists (mitigates username-enumeration via response time).
        password_ok = verify_password(
            credentials.password,
            user.hashed_password if user else _DUMMY_HASH,
        )
        if not user or not password_ok:
            raise UnauthorizedError("Invalid credentials.", code="invalid_credentials")
        if not user.is_active:
            raise UnauthorizedError("This account is disabled.", code="account_disabled")
        return user

    def _issue_tokens(self, user: User) -> Token:
        return Token(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def login(self, credentials: LoginRequest) -> Token:
        user = await self.authenticate(credentials)
        return self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> Token:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = uuid.UUID(payload["sub"])
        except (JWTError, KeyError, ValueError) as exc:
            raise UnauthorizedError(
                "Invalid or expired refresh token.", code="invalid_token"
            ) from exc

        user = await self.users.get_by_id(user_id)
        if not user or not user.is_active:
            raise UnauthorizedError("Invalid refresh token.", code="invalid_token")
        return self._issue_tokens(user)


# Precomputed bcrypt hash of a random string; used to equalize auth timing.
_DUMMY_HASH = hash_password("x" * 24)
