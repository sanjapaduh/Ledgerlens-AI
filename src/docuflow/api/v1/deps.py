from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.core.db import get_session
from docuflow.repositories.users import UserRepository
from docuflow.services.auth import AuthService


def get_auth_service(session: AsyncSession = Depends(get_session)) -> AuthService:
    return AuthService(session, UserRepository(session))