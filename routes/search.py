from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from routes.dependencies import get_document_service
from schemas.documents import SearchResponse
from services.document_service import DocumentService

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
def search_documents(
    q: Annotated[str, Query(min_length=1)],
    service: Annotated[DocumentService, Depends(get_document_service)],
    k: Annotated[int, Query(ge=1)] = 5,
) -> SearchResponse:
    if k > service.settings.max_k:
        raise HTTPException(
            status_code=422,
            detail=f"k must not exceed {service.settings.max_k}",
        )
    try:
        results = service.search(q, k)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return SearchResponse(
        query=q,
        k=k,
        ranker=service.settings.ranker,
        results=results,
    )
