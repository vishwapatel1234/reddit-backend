"""Comment service: threaded creation, O(n) tree assembly, edit and soft-delete."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models.comment import Comment
from app.models.membership import MembershipRole
from app.models.post import Post
from app.models.user import User
from app.repositories.comment import CommentRepository
from app.repositories.membership import MembershipRepository
from app.repositories.post import PostRepository
from app.repositories.vote import VoteRepository
from app.schemas.comment import CommentCreate, CommentPublic, CommentUpdate
from app.schemas.user import UserSummary

MAX_DEPTH = 10  # cap thread nesting to bound tree depth and payload size
_MOD_ROLES = (MembershipRole.owner, MembershipRole.moderator)


class CommentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.comments = CommentRepository(db)
        self.posts = PostRepository(db)
        self.memberships = MembershipRepository(db)
        self.votes = VoteRepository(db)

    async def create(
        self, author: User, post_id: uuid.UUID, payload: CommentCreate
    ) -> CommentPublic:
        post = await self.posts.get_by_id(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")
        if post.is_locked:
            raise ConflictError("This post is locked.", code="post_locked")

        depth = 0
        parent_id: uuid.UUID | None = None
        if payload.parent_id is not None:
            parent = await self.comments.get_by_id(payload.parent_id)
            if parent is None or parent.post_id != post_id or parent.is_deleted:
                raise BadRequestError("Invalid parent comment.", code="invalid_parent")
            depth = parent.depth + 1
            if depth > MAX_DEPTH:
                raise BadRequestError(
                    f"Maximum reply depth of {MAX_DEPTH} exceeded.", code="max_depth_exceeded"
                )
            parent_id = parent.id

        comment = Comment(
            post_id=post_id,
            author_id=author.id,
            parent_id=parent_id,
            body=payload.body,
            depth=depth,
        )
        self.comments.add(comment)
        await self.db.execute(
            update(Post).where(Post.id == post_id).values(comment_count=Post.comment_count + 1)
        )
        await self.db.commit()

        comment.author = author
        return self._to_public(comment, my_vote=None)

    async def get_thread(self, post_id: uuid.UUID, viewer: User | None) -> list[CommentPublic]:
        post = await self.posts.get_by_id(post_id)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")

        comments = await self.comments.list_for_post(post_id)
        my_votes: dict = {}
        if viewer is not None and comments:
            my_votes = await self.votes.votes_for_comments(viewer.id, [c.id for c in comments])
        return self._build_tree(comments, my_votes)

    async def update(
        self, comment_id: uuid.UUID, user: User, payload: CommentUpdate
    ) -> CommentPublic:
        comment = await self.comments.get_with_author(comment_id)
        if comment is None or comment.is_deleted:
            raise NotFoundError("Comment not found.", code="comment_not_found")
        if comment.author_id != user.id and not user.is_superuser:
            raise ForbiddenError("You can only edit your own comment.", code="not_author")

        comment.body = payload.body
        await self.db.commit()
        vote = await self.votes.get_for_comment(user.id, comment_id)
        return self._to_public(comment, my_vote=vote.value if vote else None)

    async def delete(self, comment_id: uuid.UUID, user: User) -> None:
        comment = await self.comments.get_by_id(comment_id)
        if comment is None or comment.is_deleted:
            raise NotFoundError("Comment not found.", code="comment_not_found")

        if comment.author_id != user.id and not user.is_superuser:
            post = await self.posts.get_by_id(comment.post_id)
            membership = await self.memberships.get(user.id, post.community_id) if post else None
            if membership is None or membership.role not in _MOD_ROLES:
                raise ForbiddenError("You can only delete your own comment.", code="not_author")

        comment.is_deleted = True  # soft delete preserves child replies
        await self.db.execute(
            update(Post)
            .where(Post.id == comment.post_id)
            .values(comment_count=Post.comment_count - 1)
        )
        await self.db.commit()

    # -- serialization helpers --------------------------------------------
    def _to_public(self, comment: Comment, my_vote: int | None) -> CommentPublic:
        author = (
            UserSummary.model_validate(comment.author)
            if comment.author is not None and not comment.is_deleted
            else None
        )
        return CommentPublic(
            id=comment.id,
            post_id=comment.post_id,
            parent_id=comment.parent_id,
            author=author,
            body="[deleted]" if comment.is_deleted else comment.body,
            depth=comment.depth,
            upvotes=comment.upvotes,
            downvotes=comment.downvotes,
            score=comment.score,
            is_deleted=comment.is_deleted,
            created_at=comment.created_at,
            updated_at=comment.updated_at,
            my_vote=my_vote,
            replies=[],
        )

    def _build_tree(
        self, comments: Sequence[Comment], my_votes: dict[uuid.UUID, int]
    ) -> list[CommentPublic]:
        """Assemble a parent/child forest in a single O(n) pass.

        `comments` arrives sorted by creation time, so replies are appended to
        each parent in chronological order. Soft-deleted nodes are retained so
        their descendants stay attached to the tree.
        """
        nodes: dict[uuid.UUID, CommentPublic] = {
            c.id: self._to_public(c, my_votes.get(c.id)) for c in comments
        }
        roots: list[CommentPublic] = []
        for comment in comments:
            node = nodes[comment.id]
            parent = nodes.get(comment.parent_id) if comment.parent_id else None
            if parent is not None:
                parent.replies.append(node)
            else:
                roots.append(node)
        return roots
