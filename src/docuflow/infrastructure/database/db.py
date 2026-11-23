from typing import AsyncIterator

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from docuflow.core.config import get_settings

engine = create_async_engine(
    get_settings().database_url
)
SessionLocal = sessionmaker(
    bind=engine,
    expire_on_commit=False
)
class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session