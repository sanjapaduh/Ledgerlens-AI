import uuid
from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from docuflow.core.config import get_settings
from docuflow.core.db import get_session
from docuflow.core.security import decode_access_token
from docuflow.domain.exceptions import OranizationNotFoundError
from docuflow.domain.interfaces import StorageProtocol
from docuflow.domain.models import User, Membership
from docuflow.domain.storage.s3 import get_s3_storage
from docuflow.repositories.documents import DocumentsRepository
from docuflow.repositories.organizations import OrganizationRepository
from docuflow.repositories.users import UserRepository
from docuflow.services.auth import AuthService
from docuflow.services.documents import DocumentService
from docuflow.services.organizations import OrganizationService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        session: AsyncSession = Depends(get_session)
        )->User:
    credentials_exception = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token", headers={"WWW-Authenticate": "Bearer"})
    try:
        user_id = decode_access_token(token)
    except (jwt.InvalidTokenError, ValueError):
        raise credentials_exception
    user = await UserRepository(session).get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise credentials_exception
    return user

async def get_membership(
        user: CurrentUser,
        org_id: uuid.UUID,
        service: Annotated[OrganizationService, Depends(get_organization_service)],
) -> Membership:
    membership = await service.get_membership(user.id, org_id)
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organization not found")
    return membership


def get_organization_service(session: AsyncSession = Depends(get_session)) -> OrganizationService:
    return OrganizationService(session, OrganizationRepository(session))


def get_auth_service(session: AsyncSession = Depends(get_session)) -> AuthService:
    return AuthService(session, UserRepository(session))


def get_storage() -> StorageProtocol:
    return get_s3_storage()


def get_document_service(
    session: AsyncSession = Depends(get_session),
    storage: StorageProtocol = Depends(get_storage),
) -> DocumentService:
    return DocumentService(session, storage, DocumentsRepository(session), get_settings().max_uploaded_bytes)

def get_task_queue() -> Callable[[str], None]:
    """Returns the function that queues a document for processing (overridden in tests)."""
    from docuflow.worker.celery_app import enqueue_document_processing

    return enqueue_document_processing


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentMembership = Annotated[Membership, Depends(get_membership)]
TaskQueue = Annotated[Callable[[str], None], Depends(get_task_queue)]

