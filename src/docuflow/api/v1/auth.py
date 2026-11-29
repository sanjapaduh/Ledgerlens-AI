from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from starlette import status

from docuflow.api.deps import get_auth_service, CurrentUser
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
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenOut:
    try:
        token = await service.login_user(form_data.username, form_data.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenOut(access_token=token, token_type="bearer")

@router.get("/me", response_model=UserOut)
async def get_current_user(
        current_user: CurrentUser
    )-> UserOut:
    return UserOut.model_validate(current_user)