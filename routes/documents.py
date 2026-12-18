from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from routes.dependencies import get_document_service
from schemas.documents import DocumentResponse
from services.document_service import DocumentService

router = APIRouter()


@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: Annotated[int, Path(ge=1)],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentResponse:
    document = service.get_document(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse.model_validate(document)
