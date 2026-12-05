import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.models import Document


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


