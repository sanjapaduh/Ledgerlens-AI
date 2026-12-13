import os

from docuflow.api.deps import get_storage, get_task_queue
from docuflow.domain.storage.memory import InMemoryStorage

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/test")
os.environ.setdefault("SECRET_KEY", "test-secret")

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from docuflow.core.db import Base, get_session
from docuflow.main import create_app

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://docuflow:docuflow_secret@localhost:5432/docuflow_test",
)


@pytest.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
def enqueued() -> list[str]:
    """Document ids the API queued for processing (no Redis in tests)."""
    return []


@pytest.fixture
async def client(engine, storage, enqueued):
    app = create_app()
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_task_queue] = lambda: enqueued.append
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.fixture
def make_user(client):
    """Registers a user, logs in, returns auth headers."""

    async def _make(email: str) -> dict[str, str]:
        creds = {"email": email, "password": "password123"}
        await client.post("/auth/register", json=creds)
        response = await client.post(
            "/auth/login", data={"username": email, "password": creds["password"]}
        )
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _make

@pytest.fixture
def storage():
    return InMemoryStorage()

@pytest.fixture
def make_org(client):
    async def _make(headers: dict[str, str], name="TestUser") -> str:
        r = await client.post("/organizations", json={"name": name}, headers=headers)
        return r.json()["id"]
    return _make

