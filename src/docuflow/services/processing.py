import asyncio
import uuid
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from docuflow.domain.models import Document, DocumentStatus
from docuflow.repositories.documents import DocumentsRepository

WorkFn = Callable[[Document], Awaitable[None]]


async def stub_work(document: Document) -> None:
    """Placeholder. Stage 4 replaces this with PDF parsing + LLM extraction."""
    await asyncio.sleep(5)


async def process_document(
    session_factory: async_sessionmaker[AsyncSession],
    organization_id: uuid.UUID,
    document_id: uuid.UUID,
    work: WorkFn = stub_work,
) -> None:
    async with session_factory() as session:
        repo = DocumentsRepository(session)
        document = await repo.get(organization_id, document_id)
        if document is None or document.status != DocumentStatus.UPLOADED.value:
            return  # missing, foreign, or already handled: do nothing

        document.status = DocumentStatus.PROCESSING.value
        await session.commit()  # now everyone can see "processing"

        try:
            await work(document)
        except Exception as exc:
            await session.rollback()
            document = await repo.get(organization_id, document_id)  # re-read
            if document is not None:
                document.status = DocumentStatus.FAILED.value
                document.error = str(exc)[:500]
                await session.commit()
        else:
            document.status = DocumentStatus.DONE.value
            document.error = None
            await session.commit()