import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.models import Document, DocumentStatus, DocumentPage


class DocumentsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, document: Document)-> Document:
        self.session.add(document)
        await self.session.flush()
        await self.session.refresh(document)
        return document

    async def get(self, organization_id: uuid.UUID, document_id: uuid.UUID)-> Document | None:
        stmt = (select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id
        ))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_organization(self, organization_id: uuid.UUID, *, limit:int, offset:int)-> list[Document]:
        #offsets it is used for pagination, it skips the first 'offset' number of records and returns the next 'limit' number of records.
        stmt = (select(Document).where(Document.organization_id == organization_id).
                order_by(Document.created_at.desc()).
                limit(limit).
                offset(offset))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, document_id: uuid.UUID) -> Document | None:
        """No tenant filter: for internal use by workers only, never call from API routes."""
        return await self.session.get(Document, document_id)

    async def claim_for_processing(self, document_id: uuid.UUID) -> bool:
        stmt = (
            update(Document)
            .where(
                Document.id == document_id,
                Document.status == DocumentStatus.UPLOADED.value,
            )
            .values(status=DocumentStatus.PROCESSING.value)
            .returning(Document.id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def set_status(
        self,
        document_id: uuid.UUID,
        status: DocumentStatus,
        error_message: str | None = None,
    ) -> None:
        await self.session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status=status.value, error=error_message)
        )


    async def add_pages(self, document_id: uuid.UUID, pages: list[str]) -> None:
        self.session.add_all(
            DocumentPage(document_id=document_id, page_number=n, text=text)
            for n, text in enumerate(pages, start=1)
        )
        await self.session.flush()


    async def save_extraction(self,
                              document_id: uuid.UUID,
                              *,
                              page_count: int,
                              extracted_data: dict[str, Any],
                              anomalies: list[dict[str, Any]]
                              ) -> None:
        stmt = (update(Document).
                where(Document.id == document_id).
                values(page_count=page_count, extracted_data=extracted_data, anomalies=anomalies))
        await self.session.execute(stmt)

    async def list_pages(self, document_id: uuid.UUID) -> list[DocumentPage]:
        stmt = (
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
