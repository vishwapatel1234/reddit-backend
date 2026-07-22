"""Authentication endpoints: register, login, refresh."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.schemas.auth import LoginRequest
from app.schemas.token import RefreshRequest, Token
from app.schemas.user import UserCreate, UserPublic
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
async def register(payload: UserCreate, db: DbSession) -> UserPublic:
    user = await AuthService(db).register(payload)
    return UserPublic.model_validate(user)


@router.post("/login", response_model=Token, summary="Exchange credentials for tokens")
async def login(payload: LoginRequest, db: DbSession) -> Token:
    return await AuthService(db).login(payload)


@router.post("/refresh", response_model=Token, summary="Refresh an access token")
async def refresh(payload: RefreshRequest, db: DbSession) -> Token:
    return await AuthService(db).refresh(payload.refresh_token)
