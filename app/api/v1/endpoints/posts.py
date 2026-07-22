"""Post endpoints: global feed, retrieval, editing, moderation, deletion, voting."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.repositories.post import FeedSort
from app.schemas.common import Page
from app.schemas.post import PostModerate, PostPublic, PostUpdate
from app.schemas.vote import VoteRequest, VoteResponse
from app.services.post import PostService
from app.services.vote import VoteService

router = APIRouter(tags=["posts"])


@router.get("/posts", response_model=Page[PostPublic], summary="Global post feed")
async def global_feed(
    db: DbSession,
    viewer: OptionalUser,
    sort: Annotated[FeedSort, Query(description="hot | new | top")] = "hot",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query()] = None,
) -> Page[PostPublic]:
    return await PostService(db).list_feed(sort=sort, limit=limit, cursor=cursor, viewer=viewer)


@router.get("/posts/{post_id}", response_model=PostPublic, summary="Get a post")
async def get_post(post_id: uuid.UUID, db: DbSession, viewer: OptionalUser) -> PostPublic:
    return await PostService(db).get(post_id, viewer)


@router.patch("/posts/{post_id}", response_model=PostPublic, summary="Edit a post (author)")
async def edit_post(
    post_id: uuid.UUID, payload: PostUpdate, current_user: CurrentUser, db: DbSession
) -> PostPublic:
    return await PostService(db).update(post_id, current_user, payload)


@router.delete(
    "/posts/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post (author or mod)",
)
async def remove_post(post_id: uuid.UUID, current_user: CurrentUser, db: DbSession) -> None:
    await PostService(db).delete(post_id, current_user)


@router.post(
    "/posts/{post_id}/moderate",
    response_model=PostPublic,
    summary="Lock / pin a post (mod)",
)
async def moderate_post(
    post_id: uuid.UUID, payload: PostModerate, current_user: CurrentUser, db: DbSession
) -> PostPublic:
    return await PostService(db).moderate(post_id, current_user, payload)


@router.post("/posts/{post_id}/vote", response_model=VoteResponse, summary="Vote on a post")
async def vote_post(
    post_id: uuid.UUID, payload: VoteRequest, current_user: CurrentUser, db: DbSession
) -> VoteResponse:
    return await VoteService(db).vote_post(current_user, post_id, payload.value)
