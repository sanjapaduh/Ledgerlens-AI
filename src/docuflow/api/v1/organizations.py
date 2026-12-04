from typing import Annotated

from fastapi import APIRouter, Depends, status

from docuflow.api.deps import (
    CurrentMembership,
    CurrentUser,
    get_organization_service,
)
from docuflow.api.v1.schemas import OrganizationCreate, OrganizationOut
from docuflow.domain.models import Organization
from docuflow.services.organizations import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])


OrgService = Annotated[OrganizationService, Depends(get_organization_service)]

@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
async def create_organizations(
        body: OrganizationCreate,
        user: CurrentUser,
        service: OrgService
)-> Organization:
    return await service.create(user, body.name)


@router.get("", response_model=list[OrganizationOut])
async def list_organization(
        user: CurrentUser,
        service: OrgService
)-> list[Organization]:
    return await service.list_for_user(user)

@router.get("/{org_id}", response_model=OrganizationOut)
async def get_organization(
        membership: CurrentMembership
       , org_id: str
)-> Organization:
    return membership.organization


