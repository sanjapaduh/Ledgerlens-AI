import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, Query
from starlette import status

from docuflow.api.deps import CurrentMembership, get_document_service
from docuflow.api.v1.schemas import DocumentOut
from docuflow.domain.exceptions import EmptyFile, FileTooLarge, UnsupportedFileType, DocumentNotFound
from docuflow.services.documents import DocumentService


from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from starlette import status

from docuflow.api.deps import CurrentMembership, get_document_service
from docuflow.api.v1.schemas import DocumentOut
from docuflow.domain.exceptions import EmptyFile, FileTooLarge, UnsupportedFileType
from docuflow.services.documents import DocumentService

router = APIRouter(
    prefix="/documents", tags=["documents"]
)

@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def create_document(membership: CurrentMembership,
                    service: Annotated[DocumentService, Depends(get_document_service)],
                    file: UploadFile)-> DocumentOut :
    data = await file.read(10 * 1024 * 1024 + 1)  # Read up to 10 MB + 1 byte
    try:

        document = await service.upload(
                             organization_id=membership.organization.id,
                             user_id=membership.user_id,
                             filename=file.filename or "document.pdf",
                             data=data,
        )
        return DocumentOut.model_validate(document)
    except EmptyFile:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is empty")
    except FileTooLarge:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is too large")
    except UnsupportedFileType:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Unsupported file type")


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(membership: CurrentMembership,
                       document_id: uuid.UUID,
                       service: Annotated[DocumentService, Depends(get_document_service)]
                       )-> DocumentOut:
    try:
        document = await service.get(membership.organization.id, document_id )
        return DocumentOut.model_validate(document)
    except DocumentNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")


@router.get("", response_model=list[DocumentOut])
async def list_documents(membership: CurrentMembership,
                         service: Annotated[DocumentService, Depends(get_document_service)],
                         limit: Annotated[int, Query(gt=0, le=100)] = 50,
                            offset: Annotated[int, Query(ge=0)] = 0
                            )-> list[DocumentOut]:
    documents = await service.list(
        membership.organization_id, limit=limit, offset=offset
    )
    return [DocumentOut.model_validate(doc) for doc in documents]