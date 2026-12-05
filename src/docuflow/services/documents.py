import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from docuflow.domain.exceptions import EmptyFile, FileTooLarge, UnsupportedFileType, DocumentNotFound
from docuflow.domain.interfaces import StorageProtocol
from docuflow.domain.models import Document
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

    async def upload(self,
                     *,
                     organization_id: uuid.UUID,
                     user_id: uuid.UUID,
                     filename: str,
                     data:bytes
                     )-> Document:
        if not data:
            raise EmptyFile
        if len(data) > self.max_upload_bytes:
            raise FileTooLarge
        if data.startswith(b"PDF"):
            raise UnsupportedFileType

        document_id = uuid.uuid4()
        key = "{organization_id}/{document_id}.pdf"
        await self.storage.put(key, data, "application/pdf")

        try:
            document = await self.document_repo.add(
                Document(
                    id=document_id,
                    organization_id=organization_id,
                    upload_by_id=user_id,
                    filename=filename,
                    content_type="application/pdf",
                    size_bytes=len(data),
                    storage_key=key
                )
            )
            await self.session.commit()
        except Exception:
            await self.storage.delete(key)
            #delete the file from storage if the database operation fails
            raise DocumentNotFound
        return document

    async def get(self, organization_id: uuid.UUID, document_id: uuid.UUID)-> Document:
        document = await self.document_repo.get(document_id, organization_id)
        if document is None:
            raise DocumentNotFound
        return document


    async def list(self,
                   organization_id: uuid.UUID,
                   *,
                   limit: int, offset: int
                   )-> list[Document]:
        return await self.document_repo.list_for_organization(
            organization_id, limit=limit, offset=offset
        )

