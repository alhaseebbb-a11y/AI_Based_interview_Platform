import asyncio
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from ai_interview_platform.domain.enums import StorageProvider
from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.database import models  # noqa: F401
from ai_interview_platform.infrastructure.database.session import Base, create_session_factory
from ai_interview_platform.main import create_app

import os

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "sqlite+aiosqlite:///test_dev.db"
)


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    return Settings(
        APP_NAME="AI Interview Platform Test",
        APP_ENV="test",
        DEBUG=True,
        DATABASE_URL=TEST_DATABASE_URL,
        CORS_ORIGINS="http://localhost:3000",
        FRONTEND_BASE_URL="http://localhost:3000",
        STORAGE_PROVIDER=StorageProvider.S3,
        AWS_S3_BUCKET="test-bucket",
    )



@pytest.fixture
def app(test_settings: Settings):
    return create_app(test_settings)


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def db_engine(test_settings: Settings) -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine(test_settings.database_url, echo=False)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
        yield engine
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(
    db_engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession, None]:
    session_factory = create_session_factory(db_engine)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def api_client(app, db_engine: AsyncEngine) -> AsyncGenerator[AsyncClient, None]:
    app.state.engine = db_engine
    app.state.session_factory = create_session_factory(db_engine)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
