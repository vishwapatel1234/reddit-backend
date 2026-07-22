"""Aggregate router for API v1 — mounted under `settings.API_V1_PREFIX`."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import auth, comments, communities, posts, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(communities.router)
api_router.include_router(posts.router)
api_router.include_router(comments.router)
