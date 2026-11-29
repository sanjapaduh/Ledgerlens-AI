import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email: str) -> User | None:
        stmt = (select(User).where(User.email == email))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
        # result.scalar_one_or_none() returns the first result or None if no results were found.
        # It raises an exception if multiple results are found.

    async def get_user_by_id(self, user_id: uuid.UUID) -> User | None:
       return await self.session.get(User, user_id)
        #self.session.get(User, user_id) retrieves a User object by its primary key (user_id).

    async def add(self, user: User) -> User | None:
         self.session.add(user)
         await self.session.flush()
         return user
         # The flush() method sends the pending changes to the database but does not commit the transaction.
         # This is useful when you want to separate repository and service layers.


