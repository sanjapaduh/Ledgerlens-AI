import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.models import User, Organization, Membership
from docuflow.repositories.organizations import OrganizationRepository


class OrganizationService:
    def __init__(self, session: AsyncSession, org: OrganizationRepository)-> None:
        self.session = session
        self.org = org


    async def create(self, user: User, name: str)-> Organization:
        org = await self.org.add(Organization(name=name))# Create a new organization
        await self.org.add_membership(
            Membership(user_id=user.id, organization_id=org.id, role="admin")
        )
        await self.session.commit()
        return org


    async def list_for_user(self, user: User)-> list[Organization]:
        result = await self.org.list_for_user(user.id)
        await self.session.commit()
        return list(result)


    async def add_membership(self, membership: Membership)-> Membership:
        await self.org.add_membership(membership)
        await self.session.commit()
        return membership


    async def get_membership(self, user_id: uuid.UUID, organization_id: uuid.UUID)-> Membership | None:
        result = await self.org.get_membership(user_id, organization_id)
        await self.session.commit()
        return result