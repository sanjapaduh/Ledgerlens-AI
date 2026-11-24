from fastapi import FastAPI

from docuflow.api.v1 import health


def create_app() -> FastAPI:
    app = FastAPI(title="DocuFlow AI")
    app.include_router(health.router)
    return app
app = create_app()