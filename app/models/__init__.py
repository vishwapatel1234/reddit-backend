"""ORM models.

Importing this package registers every model on ``Base.metadata`` — Alembic's
``env.py`` and the app both import from here so the mapper registry is complete.
"""

from app.db.base import Base
from app.models.comment import Comment
from app.models.community import Community
from app.models.membership import Membership, MembershipRole
from app.models.post import Post
from app.models.user import User
from app.models.vote import Vote

__all__ = [
    "Base",
    "Comment",
    "Community",
    "Membership",
    "MembershipRole",
    "Post",
    "User",
    "Vote",
]
