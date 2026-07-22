"""User profile endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.repositories.post import FeedSort
from app.schemas.common import Page
from app.schemas.post import PostPublic
from app.schemas.user import UserMe, UserPublic, UserUpdate
from app.services.post import PostService
from app.services.user import UserService

router = APIRouter(tags=["users"])


# NOTE: `/users/me` is declared before `/users/{username}` so it is not captured
# as a username.
@router.get("/users/me", response_model=UserMe, summary="Get my profile")
async def read_me(current_user: CurrentUser) -> UserMe:
    return UserMe.model_validate(current_user)


@router.patch("/users/me", response_model=UserMe, summary="Update my profile")
async def update_me(payload: UserUpdate, current_user: CurrentUser, db: DbSession) -> UserMe:
    user = await UserService(db).update_me(current_user, payload)
    return UserMe.model_validate(user)


@router.get("/users/{username}", response_model=UserPublic, summary="Get a public profile")
async def get_user(username: str, db: DbSession) -> UserPublic:
    user = await UserService(db).get_by_username(username)
    return UserPublic.model_validate(user)


@router.get(
    "/users/{username}/posts",
    response_model=Page[PostPublic],
    summary="List a user's posts",
)
async def get_user_posts(
    username: str,
    db: DbSession,
    viewer: OptionalUser,
    sort: Annotated[FeedSort, Query(description="hot | new | top")] = "new",
    limit: Annotated[int, Query(ge=1, le=100, description="Page size")] = 20,
    cursor: Annotated[str | None, Query(description="Opaque pagination cursor")] = None,
) -> Page[PostPublic]:
    user = await UserService(db).get_by_username(username)
    return await PostService(db).list_feed(
        sort=sort, limit=limit, cursor=cursor, author_id=user.id, viewer=viewer
    )
