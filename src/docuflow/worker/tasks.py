import asyncio
import uuid

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from docuflow.core.config import get_settings
from docuflow.repositories.documents import DocumentsRepository
from docuflow.services.DocumentProcessingService import DocumentProcessingService
from docuflow.worker.celery_app import PROCESS_DOCUMENT_TASK, celery_app


async def _process(document_id: uuid.UUID) -> None:
    # asyncio.run() makes a fresh event loop per task, and asyncpg connections are
    # bound to the loop that created them. So: own engine, no pool, dispose at the end.
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    try:
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as session:
            service = DocumentProcessingService(session, DocumentsRepository(session))
            await service.process(document_id)
    finally:
        await engine.dispose()


@celery_app.task(name=PROCESS_DOCUMENT_TASK)
def process_document(document_id: str) -> None:
    asyncio.run(_process(uuid.UUID(document_id)))