import asyncio
import uuid
from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.anomalies import check_invoice
from docuflow.domain.exceptions import DocumentNotFound
from docuflow.domain.interfaces import InvoiceExtractorProtocol, StorageProtocol
from docuflow.domain.models import DocumentStatus
from docuflow.repositories.documents import DocumentsRepository

PdfParser = Callable[[bytes], list[str]]
PageFormatter = Callable[[list[str]], str]


class DocumentProcessor:
    def __init__(
        self,
        session: AsyncSession,
        documents: DocumentsRepository,
        storage: StorageProtocol,
        extractor: InvoiceExtractorProtocol,
        parse_pdf: PdfParser,
        format_pages: PageFormatter,
    ) -> None:
        self.session = session
        self.documents = documents
        self.storage = storage
        self.extractor = extractor
        self.parse_pdf = parse_pdf
        self.format_pages = format_pages

    async def process(self, document_id: uuid.UUID) -> None:
        claimed = await self.documents.claim_for_processing(document_id)
        await self.session.commit()
        if not claimed:
            return

        try:
            await self._do_work(document_id)
        except Exception as exc:
            await self.session.rollback()
            await self.documents.set_status(
                document_id, DocumentStatus.FAILED, error_message=str(exc)[:1000]
            )
            await self.session.commit()
            raise

        await self.documents.set_status(document_id, DocumentStatus.DONE)
        await self.session.commit()

    async def _do_work(self, document_id: uuid.UUID) -> None:
        document = await self.documents.get_by_id(document_id)
        if document is None:
            raise DocumentNotFound(f"Document {document_id} disappeared")

        data = await self.storage.get(document.storage_key)
        pages = await asyncio.to_thread(self.parse_pdf, data)
        await self.documents.add_pages(document_id, pages)

        invoice = await self.extractor.extract(self.format_pages(pages))
        anomalies = check_invoice(invoice)

        await self.documents.save_extraction(
            document_id,
            page_count=len(pages),
            extracted_data=invoice.model_dump(mode="json"),
            anomalies=[a.model_dump() for a in anomalies],
        )