from sqlalchemy.ext.asyncio import AsyncSession
from docuflow.core.security import create_access_token, hash_password, verify_password
from docuflow.domain.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from docuflow.domain.models import User
from docuflow.repositories.users import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession, users: UserRepository) -> None:
        self.users = users
        self.session = session

    async def register_user(self, email: str, password: str) -> User | None:
        email = email.lower()
        if await self.users.get_user_by_email(email):
            raise EmailAlreadyExistsError
        user = await self.users.add(
            User(email=email, hashed_password=hash_password(password))
        )
        await self.session.commit()
        return user

    async def login_user(self, email: str, password: str)  -> str:
        user = await self.users.get_user_by_email(email.lower())
        if user is None or not user.is_active or not verify_password(
            password, user.hashed_password
        ):
            raise InvalidCredentialsError
        return create_access_token(user.id)
