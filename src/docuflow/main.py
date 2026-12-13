from contextlib import asynccontextmanager
from _collections_abc import AsyncIterator

from fastapi import FastAPI

from docuflow.api.v1 import health, auth, organizations,documents
from docuflow.domain.storage.s3 import get_s3_storage


@asynccontextmanager
async def lifespan(app: FastAPI)->AsyncIterator[None]:
    await get_s3_storage().ensure_bucket()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="DocuFlow AI", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(organizations.router)
    app.include_router(documents.router)
    return app


app = create_app()