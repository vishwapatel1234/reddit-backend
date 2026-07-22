"""Community lifecycle and membership service."""

from __future__ import annotations

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.community import Community
from app.models.membership import Membership, MembershipRole
from app.models.user import User
from app.repositories.community import CommunityRepository
from app.repositories.membership import MembershipRepository
from app.schemas.common import Page
from app.schemas.community import CommunityCreate, CommunityPublic, CommunityUpdate

_MOD_ROLES = (MembershipRole.owner, MembershipRole.moderator)


class CommunityService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.communities = CommunityRepository(db)
        self.memberships = MembershipRepository(db)

    async def create(self, owner: User, payload: CommunityCreate) -> Community:
        name = payload.name.lower()
        if await self.communities.name_exists(name):
            raise ConflictError("Community name is already taken.", code="community_exists")

        community = Community(
            name=name,
            display_name=payload.display_name,
            description=payload.description,
            is_private=payload.is_private,
            owner_id=owner.id,
            member_count=1,
        )
        self.communities.add(community)
        await self.db.flush()  # assign community.id before creating the membership
        self.memberships.add(
            Membership(user_id=owner.id, community_id=community.id, role=MembershipRole.owner)
        )
        await self.db.commit()
        community.viewer_role = MembershipRole.owner.value
        return community

    async def _viewer_role(self, viewer: User | None, community_id) -> str | None:
        if viewer is None:
            return None
        membership = await self.memberships.get(viewer.id, community_id)
        return membership.role.value if membership else None

    async def get_by_name(self, name: str, viewer: User | None) -> Community:
        community = await self.communities.get_by_name(name)
        if community is None:
            raise NotFoundError("Community not found.", code="community_not_found")
        community.viewer_role = await self._viewer_role(viewer, community.id)
        return community

    async def list(
        self,
        *,
        limit: int,
        cursor: str | None,
        search: str | None,
        viewer: User | None,
    ) -> Page[CommunityPublic]:
        rows, next_cursor, has_more = await self.communities.list(
            limit=limit, cursor=cursor, search=search
        )
        roles: dict = {}
        if viewer is not None and rows:
            roles = await self.memberships.roles_for_communities(viewer.id, [c.id for c in rows])
        items = []
        for community in rows:
            community.viewer_role = roles.get(community.id)
            items.append(CommunityPublic.model_validate(community))
        return Page(items=items, count=len(items), next_cursor=next_cursor, has_more=has_more)

    async def update(self, name: str, user: User, payload: CommunityUpdate) -> Community:
        community = await self.communities.get_by_name(name)
        if community is None:
            raise NotFoundError("Community not found.", code="community_not_found")

        role = await self._viewer_role(user, community.id)
        if role not in {r.value for r in _MOD_ROLES} and not user.is_superuser:
            raise ForbiddenError("Moderator privileges required.", code="not_moderator")

        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(community, field, value)
        await self.db.commit()
        community.viewer_role = role
        return community

    async def join(self, name: str, user: User) -> Community:
        community = await self.communities.get_by_name(name)
        if community is None:
            raise NotFoundError("Community not found.", code="community_not_found")

        existing = await self.memberships.get(user.id, community.id)
        if existing is not None:  # idempotent
            community.viewer_role = existing.role.value
            return community

        self.memberships.add(
            Membership(user_id=user.id, community_id=community.id, role=MembershipRole.member)
        )
        # Atomic increment avoids a read-modify-write race under concurrency.
        await self.db.execute(
            update(Community)
            .where(Community.id == community.id)
            .values(member_count=Community.member_count + 1)
        )
        await self.db.commit()
        community.member_count += 1
        community.viewer_role = MembershipRole.member.value
        return community

    async def leave(self, name: str, user: User) -> None:
        community = await self.communities.get_by_name(name)
        if community is None:
            raise NotFoundError("Community not found.", code="community_not_found")

        membership = await self.memberships.get(user.id, community.id)
        if membership is None:  # idempotent
            return
        if membership.role == MembershipRole.owner:
            raise ForbiddenError(
                "The owner cannot leave; transfer ownership or delete the community.",
                code="owner_cannot_leave",
            )

        await self.memberships.delete(membership)
        await self.db.execute(
            update(Community)
            .where(Community.id == community.id)
            .values(member_count=Community.member_count - 1)
        )
        await self.db.commit()
