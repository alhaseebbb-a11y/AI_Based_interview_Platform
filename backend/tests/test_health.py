import pytest
from httpx import ASGITransport, AsyncClient

from ai_interview_platform.domain.enums import StorageProvider
from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.storage.factory import create_object_storage
from ai_interview_platform.infrastructure.storage.s3_storage import S3ObjectStorage
from ai_interview_platform.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        APP_NAME="AI Interview Platform Test",
        APP_ENV="test",
        DEBUG=True,
        DATABASE_URL="postgresql+asyncpg://ai_interview:ai_interview_dev@localhost:5432/ai_interview",
        CORS_ORIGINS="http://localhost:3000",
        STORAGE_PROVIDER=StorageProvider.S3,
        AWS_S3_BUCKET="test-bucket",
    )


@pytest.fixture
def app(test_settings: Settings):
    return create_app(test_settings)


@pytest.mark.asyncio
async def test_root_endpoint(app) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "running"
    assert "AI Interview Platform Test" in payload["message"]


@pytest.mark.asyncio
async def test_health_endpoint(app) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_settings_parse_cors_origins() -> None:
    settings = Settings(CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000")
    assert settings.cors_origins == ["http://localhost:3000", "http://127.0.0.1:3000"]


def test_storage_factory_returns_s3_by_default(test_settings: Settings) -> None:
    storage = create_object_storage(test_settings)
    assert isinstance(storage, S3ObjectStorage)


def test_storage_factory_returns_azure_when_configured(test_settings: Settings) -> None:
    test_settings.storage_provider = StorageProvider.AZURE
    test_settings.azure_storage_connection_string = (
        "DefaultEndpointsProtocol=https;AccountName=devstoreaccount1;"
        "AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;"
        "EndpointSuffix=core.windows.net"
    )
    storage = create_object_storage(test_settings)
    from ai_interview_platform.infrastructure.storage.azure_storage import AzureBlobStorage

    assert isinstance(storage, AzureBlobStorage)
