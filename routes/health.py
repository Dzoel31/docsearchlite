from typing import Annotated

from fastapi import APIRouter, Depends

from routes.dependencies import get_document_service
from schemas.documents import HealthResponse
from services.document_service import DocumentService

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> HealthResponse:
    documents, chunks = service.counts()
    return HealthResponse(
        status="healthy",
        documents_indexed=documents,
        chunks_indexed=chunks,
        ranker=service.settings.ranker,
    )
