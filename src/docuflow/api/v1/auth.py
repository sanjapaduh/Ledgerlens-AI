from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.sql.functions import user
from starlette import status

from docuflow.api.v1.deps import get_auth_service
from docuflow.api.v1.schemas import UserOut, TokenOut, RegistrationRequest
from docuflow.domain.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from docuflow.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(
        body: RegistrationRequest,
        service: Annotated[AuthService, Depends(get_auth_service)]
        ) -> UserOut:
    try:
       user = await service.register_user(body.email, body.password)
    except EmailAlreadyExistsError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already exists")
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenOut)
async def login(
        body: RegistrationRequest,
        service: Annotated[AuthService, Depends(get_auth_service)]
    )-> TokenOut:
    try:
        token = await service.login_user(body.email, body.password)
    except InvalidCredentialsError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    return TokenOut(access_token=token, token_type="bearer")