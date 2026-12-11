import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.models import DocumentStatus
from docuflow.repositories.documents import DocumentsRepository
from docuflow.services.processing import WorkFn, stub_work


class DocumentProcessingService:
    def __init__(
        self,
        session: AsyncSession,
        documents: DocumentsRepository,
        work: WorkFn = stub_work,
    ) -> None:
        self.session = session
        self.documents = documents
        self.work = work

    async def process(self, document_id: uuid.UUID) -> None:
        if not await self.documents.claim_for_processing(document_id):
            return  # duplicate delivery or missing document
        await self.session.commit()  # "processing" is now visible to everyone

        try:
            await self._do_work(document_id)
        except Exception as exc:
            await self.session.rollback()
            await self.documents.set_status(
                document_id, DocumentStatus.FAILED, error_message=str(exc)[:1000]
            )
            await self.session.commit()
            return

        await self.documents.set_status(document_id, DocumentStatus.DONE)
        await self.session.commit()

    async def _do_work(self, document_id: uuid.UUID) -> None:
        document = await self.documents.get_by_id(document_id)
        if document is None:
            raise LookupError(f"Document {document_id} disappeared during processing")
        await self.work(document)  # Stage 4: PDF parsing + LLM extraction
