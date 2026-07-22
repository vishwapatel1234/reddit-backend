"""Post service: creation, feeds, editing, moderation, and soft-deletion."""

from __future__ import annotations

import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.ranking import hot_score
from app.models.community import Community
from app.models.membership import MembershipRole
from app.models.post import Post
from app.models.user import User
from app.repositories.community import CommunityRepository
from app.repositories.membership import MembershipRepository
from app.repositories.post import FeedSort, PostRepository
from app.repositories.vote import VoteRepository
from app.schemas.common import Page
from app.schemas.post import PostCreate, PostModerate, PostPublic, PostUpdate

_MOD_ROLES = (MembershipRole.owner, MembershipRole.moderator)


class PostService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.posts = PostRepository(db)
        self.communities = CommunityRepository(db)
        self.memberships = MembershipRepository(db)
        self.votes = VoteRepository(db)

    # -- reads -------------------------------------------------------------
    async def _my_vote(self, viewer: User | None, post_id: uuid.UUID) -> int | None:
        if viewer is None:
            return None
        vote = await self.votes.get_for_post(viewer.id, post_id)
        return vote.value if vote else None

    async def get(self, post_id: uuid.UUID, viewer: User | None) -> PostPublic:
        post = await self.posts.get_with_relations(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")
        post.my_vote = await self._my_vote(viewer, post_id)
        return PostPublic.model_validate(post)

    async def list_feed(
        self,
        *,
        sort: FeedSort,
        limit: int,
        cursor: str | None,
        community_name: str | None = None,
        author_id: uuid.UUID | None = None,
        viewer: User | None = None,
    ) -> Page[PostPublic]:
        community_id: uuid.UUID | None = None
        if community_name is not None:
            community = await self.communities.get_by_name(community_name)
            if community is None:
                raise NotFoundError("Community not found.", code="community_not_found")
            community_id = community.id

        rows, next_cursor, has_more = await self.posts.list_feed(
            sort=sort,
            limit=limit,
            cursor=cursor,
            community_id=community_id,
            author_id=author_id,
        )

        # One batched query annotates the whole page with the viewer's votes.
        votes: dict = {}
        if viewer is not None and rows:
            votes = await self.votes.votes_for_posts(viewer.id, [p.id for p in rows])

        items = []
        for post in rows:
            post.my_vote = votes.get(post.id)
            items.append(PostPublic.model_validate(post))
        return Page(items=items, count=len(items), next_cursor=next_cursor, has_more=has_more)

    # -- writes ------------------------------------------------------------
    async def create(self, author: User, community_name: str, payload: PostCreate) -> PostPublic:
        community = await self.communities.get_by_name(community_name)
        if community is None:
            raise NotFoundError("Community not found.", code="community_not_found")
        if community.is_private:
            membership = await self.memberships.get(author.id, community.id)
            if membership is None:
                raise ForbiddenError(
                    "You must be a member to post in this community.", code="not_a_member"
                )

        post = Post(
            title=payload.title.strip(),
            body=payload.body,
            url=payload.url,
            community_id=community.id,
            author_id=author.id,
        )
        self.posts.add(post)
        await self.db.flush()  # populate id + created_at for the hot-score seed
        post.hot_score = hot_score(0, 0, post.created_at)
        await self.db.execute(
            update(Community)
            .where(Community.id == community.id)
            .values(post_count=Community.post_count + 1)
        )
        await self.db.commit()

        post.author = author
        post.community = community
        post.my_vote = None
        return PostPublic.model_validate(post)

    async def update(self, post_id: uuid.UUID, user: User, payload: PostUpdate) -> PostPublic:
        post = await self.posts.get_with_relations(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")
        if post.author_id != user.id and not user.is_superuser:
            raise ForbiddenError("You can only edit your own post.", code="not_author")
        if post.is_locked:
            raise ConflictError("This post is locked.", code="post_locked")

        data = payload.model_dump(exclude_unset=True)
        if data.get("title"):
            post.title = data["title"].strip()
        if "body" in data:
            post.body = data["body"]
        await self.db.commit()
        post.my_vote = await self._my_vote(user, post_id)
        return PostPublic.model_validate(post)

    async def moderate(self, post_id: uuid.UUID, user: User, payload: PostModerate) -> PostPublic:
        post = await self.posts.get_with_relations(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")
        await self._ensure_moderator(user, post.community_id)

        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(post, field, value)
        await self.db.commit()
        post.my_vote = await self._my_vote(user, post_id)
        return PostPublic.model_validate(post)

    async def delete(self, post_id: uuid.UUID, user: User) -> None:
        post = await self.posts.get_by_id(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")
        if post.author_id != user.id and not user.is_superuser:
            await self._ensure_moderator(user, post.community_id)

        post.is_deleted = True  # soft delete keeps comment threads intact
        await self.db.execute(
            update(Community)
            .where(Community.id == post.community_id)
            .values(post_count=Community.post_count - 1)
        )
        await self.db.commit()

    async def _ensure_moderator(self, user: User, community_id: uuid.UUID) -> None:
        if user.is_superuser:
            return
        membership = await self.memberships.get(user.id, community_id)
        if membership is None or membership.role not in _MOD_ROLES:
            raise ForbiddenError("Moderator privileges required.", code="not_moderator")
