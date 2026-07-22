"""Shared schema building blocks: ORM base config and the generic paginated page."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    """Base for response models read directly from ORM instances."""

    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    """A single page of a keyset-paginated collection.

    `next_cursor` is an opaque token; pass it back as `?cursor=` to fetch the
    following page. It is `null` when the end of the collection is reached.
    """

    items: list[T]
    count: int = Field(description="Number of items returned in this page")
    next_cursor: str | None = Field(default=None, description="Cursor for the next page")
    has_more: bool = Field(default=False, description="Whether more items exist")


class Message(BaseModel):
    detail: str
