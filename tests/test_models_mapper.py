"""Validate ORM mapper configuration and metadata without a database.

`configure_mappers()` forces SQLAlchemy to resolve every relationship (including
the self-referential comment thread and all `back_populates` pairings), so a
misconfiguration fails here instead of at first request.
"""

from __future__ import annotations

from sqlalchemy.orm import configure_mappers

import app.models  # noqa: F401  (registers all models)
from app.db.base import Base

EXPECTED_TABLES = {"users", "communities", "memberships", "posts", "comments", "votes"}


def test_all_mappers_configure():
    configure_mappers()


def test_metadata_contains_all_tables():
    assert set(Base.metadata.tables) >= EXPECTED_TABLES


def test_vote_partial_unique_indexes_present():
    votes = Base.metadata.tables["votes"]
    index_names = {ix.name for ix in votes.indexes}
    assert {"uq_votes_user_post", "uq_votes_user_comment"} <= index_names


def test_post_keyset_indexes_present():
    posts = Base.metadata.tables["posts"]
    index_names = {ix.name for ix in posts.indexes}
    assert {"ix_posts_new", "ix_posts_top", "ix_posts_hot"} <= index_names
