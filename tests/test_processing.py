import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from docuflow.domain.exceptions import InvalidPdf
from docuflow.domain.invoice import InvoiceData
from docuflow.domain.models import Document, DocumentPage, Organization
from docuflow.infrastructure.llm.stub import empty_invoice
from docuflow.infrastructure.pdf import extract_pages, format_pages
from docuflow.repositories.documents import DocumentsRepository
from docuflow.services.processing import DocumentProcessor
from tests.pdf_factory import make_pdf


class FakeExtractor:
    def __init__(self, result: InvoiceData | None = None) -> None:
        self.result = result or empty_invoice()
        self.received: list[str] = []

    async def extract(self, text: str) -> InvoiceData:
        self.received.append(text)
        return self.result


@pytest.fixture
def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def extractor():
    return FakeExtractor()


@pytest.fixture
def make_document(session_factory, storage):
    async def _make(content: bytes) -> uuid.UUID:
        async with session_factory() as session:
            org = Organization(name="Acme")
            session.add(org)
            await session.flush()
            key = f"{org.id}/test.pdf"
            await storage.put(key, content, "application/pdf")
            doc = Document(
                organization_id=org.id,
                filename="test.pdf",
                content_type="application/pdf",
                size_bytes=len(content),
                storage_key=key,
            )
            session.add(doc)
            await session.commit()
            return doc.id

    return _make


async def run(session_factory, storage, extractor, document_id):
    async with session_factory() as session:
        processor = DocumentProcessor(
            session,
            DocumentsRepository(session),
            storage=storage,
            extractor=extractor,
            parse_pdf=extract_pages,
            format_pages=format_pages,
        )
        await processor.process(document_id)


async def load(session_factory, document_id):
    async with session_factory() as session:
        doc = await session.get(Document, document_id)
        result = await session.execute(
            select(DocumentPage).where(DocumentPage.document_id == document_id)
        )
        return doc, list(result.scalars().all())


async def test_full_pipeline(session_factory, storage, extractor, make_document):
    doc_id = await make_document(make_pdf("Invoice FV/7/2026", "Total 123.00"))

    await run(session_factory, storage, extractor, doc_id)

    doc, pages = await load(session_factory, doc_id)
    assert doc.status == "done"
    assert doc.page_count == 2
    assert len(pages) == 2
    assert "[page 2]" in extractor.received[0]  # extractor got page markers
    assert doc.extracted_data["invoice_number"] is None
    assert "missing_total" in [a["code"] for a in doc.anomalies]


async def test_invalid_pdf_fails_without_partial_data(
    session_factory, storage, extractor, make_document
):
    doc_id = await make_document(b"%PDF-1.4 broken")

    with pytest.raises(InvalidPdf):
        await run(session_factory, storage, extractor, doc_id)

    doc, pages = await load(session_factory, doc_id)
    assert doc.status == "failed"
    assert "Invalid or corrupted PDF" in doc.error
    assert pages == []
    assert extractor.received == []


async def test_extractor_failure_rolls_back_pages(session_factory, storage, make_document):
    class BrokenExtractor(FakeExtractor):
        async def extract(self, text: str) -> InvoiceData:
            raise RuntimeError("LLM is down")

    doc_id = await make_document(make_pdf("Invoice"))

    with pytest.raises(RuntimeError):
        await run(session_factory, storage, BrokenExtractor(), doc_id)

    doc, pages = await load(session_factory, doc_id)
    assert doc.status == "failed"
    assert doc.error == "LLM is down"
    assert pages == []  # rollback removed pages written before the failure


async def test_second_run_does_nothing(session_factory, storage, extractor, make_document):
    doc_id = await make_document(make_pdf("Invoice"))

    await run(session_factory, storage, extractor, doc_id)
    await run(session_factory, storage, extractor, doc_id)

    assert len(extractor.received) == 1
