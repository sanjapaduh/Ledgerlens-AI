from cgitb import text
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.infrastructure.database.db import get_session

router = APIRouter(
    tags=["health"],
)
@router.get("/health")
async def health_check():
    return {"status": "ok"}

@router.get("/health/db")
async def health_db(session: AsyncSession = Depends(get_session)):
    await session.execute(text("SELECT 1"))
    return {"db": "ok"}