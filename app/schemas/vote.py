"""Vote schemas."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field


class VoteRequest(BaseModel):
    # 1 = upvote, -1 = downvote, 0 = clear an existing vote.
    value: Literal[-1, 0, 1] = Field(description="1 upvote, -1 downvote, 0 to remove")


class VoteResponse(BaseModel):
    target_id: uuid.UUID
    target_type: Literal["post", "comment"]
    my_vote: int
    upvotes: int
    downvotes: int
    score: int
