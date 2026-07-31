import base64
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone

from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import BlobSasPermissions, ContentSettings, generate_blob_sas
from azure.storage.blob.aio import BlobServiceClient

from ai_interview_platform.domain.interfaces.storage import ObjectStorage
from ai_interview_platform.infrastructure.config.settings import Settings


class AzureBlobStorage(ObjectStorage):
    """Azure Blob Storage implementation with block-blob streaming uploads."""

    def __init__(self, settings: Settings) -> None:
        if not settings.azure_storage_connection_string:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING is required for Azure storage.")
        self._container_name = settings.azure_container_name
        self._service_client = BlobServiceClient.from_connection_string(
            settings.azure_storage_connection_string
        )

    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str,
    ) -> str:
        blob_client = self._service_client.get_blob_client(
            container=self._container_name,
            blob=key,
        )
        await blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
        return blob_client.url

    async def upload_stream(
        self,
        key: str,
        stream: AsyncIterator[bytes],
        content_type: str,
    ) -> str:
        blob_client = self._service_client.get_blob_client(
            container=self._container_name,
            blob=key,
        )
        block_ids: list[str] = []
        block_index = 0

        async for chunk in stream:
            if not chunk:
                continue
            block_id = base64.b64encode(f"{block_index:06d}".encode()).decode()
            await blob_client.stage_block(block_id=block_id, data=chunk)
            block_ids.append(block_id)
            block_index += 1

        if not block_ids:
            raise ValueError("Upload stream contained no data.")

        await blob_client.commit_block_list(
            block_ids,
            content_settings=ContentSettings(content_type=content_type),
        )
        return blob_client.url

    async def delete_object(self, key: str) -> None:
        blob_client = self._service_client.get_blob_client(
            container=self._container_name,
            blob=key,
        )
        try:
            await blob_client.delete_blob()
        except ResourceNotFoundError:
            return

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        blob_client = self._service_client.get_blob_client(
            container=self._container_name,
            blob=key,
        )
        credential = self._service_client.credential
        account_key = getattr(credential, "account_key", None)
        if not account_key:
            return blob_client.url

        sas_token = generate_blob_sas(
            account_name=self._service_client.account_name,
            container_name=self._container_name,
            blob_name=key,
            account_key=account_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
        )
        return f"{blob_client.url}?{sas_token}"
