import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, Query
from starlette import status

from docuflow.api.deps import CurrentMembership, TaskQueue, get_document_service
from docuflow.api.v1.schemas import DocumentOut, DocumentPageOut
from docuflow.domain.exceptions import EmptyFile, FileTooLarge, UnsupportedFileType, DocumentNotFound
from docuflow.services.documents import DocumentService

router = APIRouter(
    prefix="/documents", tags=["documents"]
)

@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def create_document(membership: CurrentMembership,
                    service: Annotated[DocumentService, Depends(get_document_service)],
                    enqueue: TaskQueue,
                    file: UploadFile)-> DocumentOut :
    data = await file.read(10 * 1024 * 1024 + 1)  # Read up to 10 MB + 1 byte
    try:

        document = await service.upload(
                             organization_id=membership.organization.id,
                             user_id=membership.user_id,
                             filename=file.filename or "document.pdf",
                             data=data,
        )
    except EmptyFile:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is empty")
    except FileTooLarge:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is too large")
    except UnsupportedFileType:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Unsupported file type")
    enqueue(str(document.id))  # after commit, so the worker can see the row
    return DocumentOut.model_validate(document)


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
    documents = await service.list_documents(
        membership.organization_id, limit=limit, offset=offset
    )
    return [DocumentOut.model_validate(doc) for doc in documents]


@router.get("/{document_id}/pages", response_model=list[DocumentPageOut])
async def list_document_pages(membership: CurrentMembership,
                              document_id: uuid.UUID,
                              service: Annotated[DocumentService, Depends(get_document_service)]
                              )->list[DocumentPageOut]:
    try:
        pages = await service.list_pages(membership.organization.id, document_id)
        return [DocumentPageOut.model_validate(page) for page in pages]
    except DocumentNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")