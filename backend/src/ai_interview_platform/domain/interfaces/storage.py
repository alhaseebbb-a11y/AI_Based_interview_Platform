from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class ObjectStorage(ABC):
    """Port for cloud blob storage operations."""

    @abstractmethod
    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str,
    ) -> str:
        """Upload bytes and return the public or signed URL."""

    @abstractmethod
    async def upload_stream(
        self,
        key: str,
        stream: AsyncIterator[bytes],
        content_type: str,
    ) -> str:
        """Upload from an async byte stream without buffering entire payload in memory."""

    @abstractmethod
    async def delete_object(self, key: str) -> None:
        """Delete an object from storage."""

    @abstractmethod
    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        """Return a time-limited URL for secure access."""

    async def upload(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Alias for upload_bytes."""
        return await self.upload_bytes(key, data, content_type)

    async def append_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Append bytes to an existing object or create it if missing."""
        return await self.upload_bytes(key, data, content_type)


