from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from config.settings import Settings
from routes.documents import router as documents_router
from routes.health import router as health_router
from routes.ingest import router as ingest_router
from routes.search import router as search_router
from services.database import DocumentDatabase
from services.document_service import DocumentService


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings()
    database = DocumentDatabase(app_settings.database_path)
    service = DocumentService(app_settings, database)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        service.initialize()
        yield

    app = FastAPI(
        title="DocSearch Lite",
        description="Offline document search API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.document_service = service
    app.include_router(documents_router)
    app.include_router(health_router)
    app.include_router(ingest_router)
    app.include_router(search_router)
    return app


app = create_app()
