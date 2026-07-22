"""Comment endpoints: threaded listing, creation, editing, deletion, voting."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.schemas.comment import CommentCreate, CommentPublic, CommentUpdate
from app.schemas.vote import VoteRequest, VoteResponse
from app.services.comment import CommentService
from app.services.vote import VoteService

router = APIRouter(tags=["comments"])


@router.get(
    "/posts/{post_id}/comments",
    response_model=list[CommentPublic],
    summary="Get a post's comment thread",
)
async def list_comments(
    post_id: uuid.UUID, db: DbSession, viewer: OptionalUser
) -> list[CommentPublic]:
    return await CommentService(db).get_thread(post_id, viewer)


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Comment on a post (or reply via parent_id)",
)
async def add_comment(
    post_id: uuid.UUID, payload: CommentCreate, current_user: CurrentUser, db: DbSession
) -> CommentPublic:
    return await CommentService(db).create(current_user, post_id, payload)


@router.patch(
    "/comments/{comment_id}",
    response_model=CommentPublic,
    summary="Edit a comment (author)",
)
async def edit_comment(
    comment_id: uuid.UUID, payload: CommentUpdate, current_user: CurrentUser, db: DbSession
) -> CommentPublic:
    return await CommentService(db).update(comment_id, current_user, payload)


@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a comment (author or mod)",
)
async def remove_comment(comment_id: uuid.UUID, current_user: CurrentUser, db: DbSession) -> None:
    await CommentService(db).delete(comment_id, current_user)


@router.post(
    "/comments/{comment_id}/vote",
    response_model=VoteResponse,
    summary="Vote on a comment",
)
async def vote_comment(
    comment_id: uuid.UUID, payload: VoteRequest, current_user: CurrentUser, db: DbSession
) -> VoteResponse:
    return await VoteService(db).vote_comment(current_user, comment_id, payload.value)
