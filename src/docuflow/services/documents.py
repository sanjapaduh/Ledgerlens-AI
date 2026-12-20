import uuid
from pathlib import PurePath

from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.exceptions import EmptyFile, FileTooLarge, UnsupportedFileType, DocumentNotFound
from docuflow.domain.interfaces import StorageProtocol
from docuflow.domain.models import Document, DocumentPage
from docuflow.repositories.documents import DocumentsRepository


class DocumentService:
    def __init__(self,
                 session: AsyncSession,
                 storage: StorageProtocol,
                 document_repo: DocumentsRepository,
                 max_upload_bytes: int
                 )-> None:
        self.storage = storage
        self.session = session
        self.document_repo = document_repo
        self.max_upload_bytes = max_upload_bytes

    async def upload(
            self,
            *,
            organization_id: uuid.UUID,
            user_id: uuid.UUID,
            filename: str,
            data: bytes,
    ) -> Document:
        if not data:
            raise EmptyFile
        if len(data) > self.max_upload_bytes:
            raise FileTooLarge
        if not data.startswith(b"%PDF-"):  # check content, not the client's claim
            raise UnsupportedFileType

        document_id = uuid.uuid4()
        key = f"{organization_id}/{document_id}.pdf"

        await self.storage.put(key, data, "application/pdf")
        try:
            document = await self.document_repo.add(
                Document(
                    id=document_id,
                    organization_id=organization_id,
                    upload_by_id=user_id,
                    filename=PurePath(filename).name[:255] or "document.pdf",
                    content_type="application/pdf",
                    size_bytes=len(data),
                    storage_key=key,
                )
            )
            await self.session.commit()
        except Exception:
            await self.storage.delete(key)  # don't leave an orphan file
            raise
        return document

    async def get(self, organization_id: uuid.UUID, document_id: uuid.UUID)-> Document:
        document = await self.document_repo.get(organization_id, document_id)
        if document is None:
            raise DocumentNotFound
        return document


    async def list_documents(self,
                   organization_id: uuid.UUID,
                   *,
                   limit: int, offset: int
                   )-> list[Document]:
        return await self.document_repo.list_for_organization(
            organization_id, limit=limit, offset=offset
        )

    async def list_pages(self,
                         organization_id: uuid.UUID,
                         document_id: uuid.UUID,
                         )->list[DocumentPage]:
        await self.get(organization_id, document_id)  # raises DocumentNotFound for foreign/missing docs
        return await self.document_repo.list_pages(document_id)

