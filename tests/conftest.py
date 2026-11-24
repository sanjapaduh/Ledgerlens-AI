import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://docuflow:docuflow@localhost:5432/docuflow")
os.environ.setdefault("SECRET_KEY", "test-secret-key")

import pytest
from httpx import AsyncClient, ASGITransport

from docuflow.main import create_app

@pytest.fixture
async def client():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac