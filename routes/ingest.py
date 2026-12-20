from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from routes.dependencies import get_document_service
from schemas.documents import IngestResponse
from services.document_service import DocumentService

router = APIRouter()
ALLOWED_SUFFIXES = {".md", ".txt"}


@router.post(
    "/ingest",
    response_model=IngestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_documents(
    files: Annotated[list[UploadFile], File(description="UTF-8 .txt or .md files")],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> IngestResponse:
    max_size = service.settings.max_file_size_bytes
    max_files = service.settings.max_upload_files

    if len(files) > max_files:
        raise HTTPException(
            status_code=413,
            detail=f"Maximum {max_files} files per request",
        )

    uploads: list[tuple[str, bytes, str]] = []
    total_upload_bytes = 0
    for upload in files:
        filename = Path((upload.filename or "").replace("\\", "/")).name
        if not filename or filename in {".", ".."}:
            raise HTTPException(status_code=422, detail="Invalid filename")

        if Path(filename).suffix.lower() not in ALLOWED_SUFFIXES:
            raise HTTPException(
                status_code=415,
                detail="Only .txt and .md files are supported",
            )

        raw = await upload.read(max_size + 1)
        if not raw:
            raise HTTPException(status_code=422, detail=f"{filename} is empty")
        if len(raw) > max_size:
            raise HTTPException(
                status_code=413,
                detail=f"{filename} exceeds the {max_size} byte limit",
            )
        total_upload_bytes += len(raw)
        if total_upload_bytes > service.settings.max_total_upload_bytes:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Combined upload size exceeds the "
                    f"{service.settings.max_total_upload_bytes} byte limit"
                ),
            )

        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise HTTPException(
                status_code=422,
                detail=f"{filename} must be valid UTF-8 text",
            ) from error

        if not text.strip():
            raise HTTPException(status_code=422, detail=f"{filename} contains no text")

        uploads.append((filename, raw, text))

    try:
        return service.ingest(uploads)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
