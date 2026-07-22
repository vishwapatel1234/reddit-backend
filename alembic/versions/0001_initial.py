"""initial schema: users, communities, memberships, posts, comments, votes

Revision ID: 0001
Revises:
Create Date: 2026-07-21

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    membership_role = postgresql.ENUM(
        "member", "moderator", "owner", name="membership_role"
    )
    membership_role.create(op.get_bind(), checkfirst=True)

    # -- users -------------------------------------------------------------
    op.create_table(
        "users",
        sa.Column("id", UUID, nullable=False),
        sa.Column("username", sa.String(32), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(64), nullable=True),
        sa.Column("bio", sa.String(500), nullable=True),
        sa.Column("avatar_url", sa.String(512), nullable=True),
        sa.Column("karma", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_superuser", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # -- communities -------------------------------------------------------
    op.create_table(
        "communities",
        sa.Column("id", UUID, nullable=False),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("display_name", sa.String(64), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("is_private", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("owner_id", UUID, nullable=False),
        sa.Column("member_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("post_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_communities"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"],
            name="fk_communities_owner_id_users", ondelete="CASCADE",
        ),
    )
    op.create_index("ix_communities_name", "communities", ["name"], unique=True)
    op.create_index("ix_communities_owner_id", "communities", ["owner_id"])

    # -- memberships -------------------------------------------------------
    op.create_table(
        "memberships",
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("community_id", UUID, nullable=False),
        sa.Column(
            "role",
            postgresql.ENUM("member", "moderator", "owner", name="membership_role", create_type=False),
            server_default="member",
            nullable=False,
        ),
        *_timestamps(),
        sa.PrimaryKeyConstraint("user_id", "community_id", name="pk_memberships"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name="fk_memberships_user_id_users", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["community_id"], ["communities.id"],
            name="fk_memberships_community_id_communities", ondelete="CASCADE",
        ),
    )
    op.create_index("ix_memberships_community_id", "memberships", ["community_id"])

    # -- posts -------------------------------------------------------------
    op.create_table(
        "posts",
        sa.Column("id", UUID, nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("url", sa.String(2048), nullable=True),
        sa.Column("community_id", UUID, nullable=False),
        sa.Column("author_id", UUID, nullable=False),
        sa.Column("upvotes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("downvotes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("score", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("comment_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("hot_score", sa.Float(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_locked", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_pinned", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_posts"),
        sa.ForeignKeyConstraint(
            ["community_id"], ["communities.id"],
            name="fk_posts_community_id_communities", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"],
            name="fk_posts_author_id_users", ondelete="CASCADE",
        ),
    )
    op.create_index("ix_posts_new", "posts", ["created_at", "id"])
    op.create_index("ix_posts_top", "posts", ["score", "id"])
    op.create_index("ix_posts_hot", "posts", ["hot_score", "id"])
    op.create_index("ix_posts_community_new", "posts", ["community_id", "created_at", "id"])
    op.create_index("ix_posts_author_id", "posts", ["author_id"])

    # -- comments ----------------------------------------------------------
    op.create_table(
        "comments",
        sa.Column("id", UUID, nullable=False),
        sa.Column("post_id", UUID, nullable=False),
        sa.Column("author_id", UUID, nullable=False),
        sa.Column("parent_id", UUID, nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("depth", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("upvotes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("downvotes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("score", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_comments"),
        sa.ForeignKeyConstraint(
            ["post_id"], ["posts.id"],
            name="fk_comments_post_id_posts", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"],
            name="fk_comments_author_id_users", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"], ["comments.id"],
            name="fk_comments_parent_id_comments", ondelete="CASCADE",
        ),
    )
    op.create_index("ix_comments_post_created", "comments", ["post_id", "created_at", "id"])
    op.create_index("ix_comments_author_id", "comments", ["author_id"])
    op.create_index("ix_comments_parent_id", "comments", ["parent_id"])

    # -- votes -------------------------------------------------------------
    op.create_table(
        "votes",
        sa.Column("id", UUID, nullable=False),
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("post_id", UUID, nullable=True),
        sa.Column("comment_id", UUID, nullable=True),
        sa.Column("value", sa.SmallInteger(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_votes"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name="fk_votes_user_id_users", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["post_id"], ["posts.id"],
            name="fk_votes_post_id_posts", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["comment_id"], ["comments.id"],
            name="fk_votes_comment_id_comments", ondelete="CASCADE",
        ),
        sa.CheckConstraint("value IN (-1, 1)", name="ck_votes_value_range"),
        sa.CheckConstraint(
            "(post_id IS NOT NULL) <> (comment_id IS NOT NULL)",
            name="ck_votes_single_target",
        ),
    )
    op.create_index("ix_votes_user_id", "votes", ["user_id"])
    op.create_index(
        "uq_votes_user_post",
        "votes",
        ["user_id", "post_id"],
        unique=True,
        postgresql_where=sa.text("post_id IS NOT NULL"),
    )
    op.create_index(
        "uq_votes_user_comment",
        "votes",
        ["user_id", "comment_id"],
        unique=True,
        postgresql_where=sa.text("comment_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_table("votes")
    op.drop_table("comments")
    op.drop_table("posts")
    op.drop_table("memberships")
    op.drop_table("communities")
    op.drop_table("users")
    postgresql.ENUM(name="membership_role").drop(op.get_bind(), checkfirst=True)
