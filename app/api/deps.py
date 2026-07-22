"""Reusable FastAPI dependencies: DB session and JWT authentication."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user import UserRepository

DbSession = Annotated[AsyncSession, Depends(get_db)]

# auto_error=False so we can distinguish "no token" (optional routes) from
# "bad token" and return our own error envelope.
_bearer_scheme = HTTPBearer(auto_error=False, description="JWT access token")
BearerCreds = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)]


async def _user_from_token(token: str, db: AsyncSession) -> User:
    try:
        payload = decode_token(token, expected_type="access")
        user_id = uuid.UUID(payload["sub"])
    except (JWTError, KeyError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired token.", code="invalid_token") from exc

    user = await UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive.", code="invalid_token")
    return user


async def get_current_user(credentials: BearerCreds, db: DbSession) -> User:
    """Require a valid access token; raise 401 otherwise."""
    if credentials is None:
        raise UnauthorizedError("Not authenticated.", code="not_authenticated")
    return await _user_from_token(credentials.credentials, db)


async def get_optional_user(credentials: BearerCreds, db: DbSession) -> User | None:
    """Return the user if a valid token is present, else None (never raises).

    Used by public reads (feeds, threads) to annotate the viewer's own votes.
    """
    if credentials is None:
        return None
    try:
        return await _user_from_token(credentials.credentials, db)
    except UnauthorizedError:
        return None


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
