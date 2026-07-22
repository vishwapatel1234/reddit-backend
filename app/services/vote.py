"""Vote service: idempotent up/down/clear voting with race-safe tally updates.

The target row (post or comment) is locked with ``SELECT ... FOR UPDATE`` for the
duration of the mutation, so concurrent votes on the same item serialize and the
denormalized counters never drift.
"""

from __future__ import annotations

import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.ranking import hot_score
from app.models.comment import Comment
from app.models.post import Post
from app.models.user import User
from app.models.vote import Vote
from app.repositories.vote import VoteRepository
from app.schemas.vote import VoteResponse


def _vote_delta(old: int, new: int) -> tuple[int, int, int, int]:
    """Return (d_upvotes, d_downvotes, d_score, d_karma) for a vote old -> new.

    Values are in {-1, 0, 1}. Score and karma both change by ``new - old`` since a
    vote's contribution to net score equals its value.
    """
    up = (1 if new == 1 else 0) - (1 if old == 1 else 0)
    down = (1 if new == -1 else 0) - (1 if old == -1 else 0)
    return up, down, new - old, new - old


class VoteService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.votes = VoteRepository(db)

    async def vote_post(self, user: User, post_id: uuid.UUID, value: int) -> VoteResponse:
        post = await self.db.get(Post, post_id, with_for_update=True)
        if post is None or post.is_deleted:
            raise NotFoundError("Post not found.", code="post_not_found")

        existing = await self.votes.get_for_post(user.id, post_id)
        old = existing.value if existing else 0

        if old != value:
            if existing is None:
                self.db.add(Vote(user_id=user.id, post_id=post_id, value=value))
            elif value == 0:
                await self.db.delete(existing)
            else:
                existing.value = value

            d_up, d_down, d_score, d_karma = _vote_delta(old, value)
            post.upvotes += d_up
            post.downvotes += d_down
            post.score += d_score
            post.hot_score = hot_score(post.upvotes, post.downvotes, post.created_at)

            if d_karma and post.author_id != user.id:
                await self.db.execute(
                    update(User).where(User.id == post.author_id).values(karma=User.karma + d_karma)
                )
            await self.db.commit()

        return VoteResponse(
            target_id=post_id,
            target_type="post",
            my_vote=value,
            upvotes=post.upvotes,
            downvotes=post.downvotes,
            score=post.score,
        )

    async def vote_comment(self, user: User, comment_id: uuid.UUID, value: int) -> VoteResponse:
        comment = await self.db.get(Comment, comment_id, with_for_update=True)
        if comment is None or comment.is_deleted:
            raise NotFoundError("Comment not found.", code="comment_not_found")

        existing = await self.votes.get_for_comment(user.id, comment_id)
        old = existing.value if existing else 0

        if old != value:
            if existing is None:
                self.db.add(Vote(user_id=user.id, comment_id=comment_id, value=value))
            elif value == 0:
                await self.db.delete(existing)
            else:
                existing.value = value

            d_up, d_down, d_score, d_karma = _vote_delta(old, value)
            comment.upvotes += d_up
            comment.downvotes += d_down
            comment.score += d_score

            if d_karma and comment.author_id != user.id:
                await self.db.execute(
                    update(User)
                    .where(User.id == comment.author_id)
                    .values(karma=User.karma + d_karma)
                )
            await self.db.commit()

        return VoteResponse(
            target_id=comment_id,
            target_type="comment",
            my_vote=value,
            upvotes=comment.upvotes,
            downvotes=comment.downvotes,
            score=comment.score,
        )
