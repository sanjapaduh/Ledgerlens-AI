import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from docuflow.domain.models import Organization, Membership


class OrganizationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session


    async def add(self, organization: Organization)->Organization:
        self.session.add(organization)
        await self.session.flush()
        return organization


    async def add_membership(self, membership: Membership)->Membership:
        self.session.add(membership)
        await self.session.flush()
        return membership


    async def list_for_user(self, user_id: uuid.UUID) -> list[Organization]:
        stmt = (
            select(Organization).join(Membership).where(Membership.user_id == user_id).order_by(Organization.name)
        )
        result = await self.session.execute(stmt)
        #the flush() sends the changes to the database but doesnt commit the transaction

        return list(result.scalars().all())


    async def get_membership(self, user_id: uuid.UUID, organization_id: uuid.UUID) -> Membership | None:
        stmt = (
            select(Membership)
            .options(joinedload(Membership.organization))
            .where(
                Membership.user_id == user_id,
                Membership.organization_id == organization_id
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()




