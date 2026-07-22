"""Community and membership endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.repositories.post import FeedSort
from app.schemas.common import Page
from app.schemas.community import CommunityCreate, CommunityPublic, CommunityUpdate
from app.schemas.post import PostCreate, PostPublic
from app.services.community import CommunityService
from app.services.post import PostService

router = APIRouter(prefix="/communities", tags=["communities"])


@router.post(
    "",
    response_model=CommunityPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a community",
)
async def create_community(
    payload: CommunityCreate, current_user: CurrentUser, db: DbSession
) -> CommunityPublic:
    community = await CommunityService(db).create(current_user, payload)
    return CommunityPublic.model_validate(community)


@router.get("", response_model=Page[CommunityPublic], summary="List / search communities")
async def list_communities(
    db: DbSession,
    viewer: OptionalUser,
    q: Annotated[str | None, Query(description="Search by name or display name")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query()] = None,
) -> Page[CommunityPublic]:
    return await CommunityService(db).list(limit=limit, cursor=cursor, search=q, viewer=viewer)


@router.get("/{name}", response_model=CommunityPublic, summary="Get a community")
async def get_community(name: str, db: DbSession, viewer: OptionalUser) -> CommunityPublic:
    community = await CommunityService(db).get_by_name(name, viewer)
    return CommunityPublic.model_validate(community)


@router.patch("/{name}", response_model=CommunityPublic, summary="Update a community (mod)")
async def update_community(
    name: str, payload: CommunityUpdate, current_user: CurrentUser, db: DbSession
) -> CommunityPublic:
    community = await CommunityService(db).update(name, current_user, payload)
    return CommunityPublic.model_validate(community)


@router.post("/{name}/join", response_model=CommunityPublic, summary="Join a community")
async def join_community(name: str, current_user: CurrentUser, db: DbSession) -> CommunityPublic:
    community = await CommunityService(db).join(name, current_user)
    return CommunityPublic.model_validate(community)


@router.delete(
    "/{name}/leave",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Leave a community",
)
async def leave_community(name: str, current_user: CurrentUser, db: DbSession) -> None:
    await CommunityService(db).leave(name, current_user)


@router.get(
    "/{name}/posts",
    response_model=Page[PostPublic],
    summary="A community's feed",
)
async def community_feed(
    name: str,
    db: DbSession,
    viewer: OptionalUser,
    sort: Annotated[FeedSort, Query(description="hot | new | top")] = "hot",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query()] = None,
) -> Page[PostPublic]:
    return await PostService(db).list_feed(
        sort=sort, limit=limit, cursor=cursor, community_name=name, viewer=viewer
    )


@router.post(
    "/{name}/posts",
    response_model=PostPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a post to a community",
)
async def submit_post(
    name: str, payload: PostCreate, current_user: CurrentUser, db: DbSession
) -> PostPublic:
    return await PostService(db).create(current_user, name, payload)
