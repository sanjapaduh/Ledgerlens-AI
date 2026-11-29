from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.core.db import get_session

router = APIRouter(
    prefix="/health",
    tags=["health"]
)

@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}

@router.get("/health/db")
async def health_db(session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"db": "ok"}


