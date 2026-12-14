import uuid
from typing import Protocol

from docuflow.domain.invoice import InvoiceData


class StorageProtocol(Protocol):
    async def put(self, key: str, data: bytes, content_type: str) -> None: ...
    async def get(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...


class TaskQueueProtocol(Protocol):
    async def enqueue_document_processing(self, document_id: uuid.UUID) -> None: ...


class InvoiceExtractorProtocol(Protocol):
    async def extract(self, text: str) -> InvoiceData: ...