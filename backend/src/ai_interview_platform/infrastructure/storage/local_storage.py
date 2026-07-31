from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

from ai_interview_platform.domain.interfaces.storage import ObjectStorage


class LocalStorage(ObjectStorage):
    """Local filesystem implementation of ObjectStorage."""

    SUBDIRECTORIES = [
        "uploads",
        "resumes",
        "recordings",
        "reports",
        "profile_images",
        "temp",
    ]

    def __init__(
        self,
        base_dir: str = "storage",
        base_url: str = "http://localhost:8000",
    ) -> None:
        self._base_dir = Path(base_dir)
        self._base_url = base_url.rstrip("/")

        # Ensure root storage and standard subdirectories exist
        self._base_dir.mkdir(parents=True, exist_ok=True)
        for subdir in self.SUBDIRECTORIES:
            (self._base_dir / subdir).mkdir(parents=True, exist_ok=True)

    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        target_path = self._base_dir / key
        target_path.parent.mkdir(parents=True, exist_ok=True)

        target_path.write_bytes(data)
        normalized_key = key.replace("\\", "/")
        return f"{self._base_url}/storage/{normalized_key}"

    async def append_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        target_path = self._base_dir / key
        target_path.parent.mkdir(parents=True, exist_ok=True)

        with target_path.open("ab") as f:
            f.write(data)

        normalized_key = key.replace("\\", "/")
        return f"{self._base_url}/storage/{normalized_key}"


    async def upload_stream(
        self,
        key: str,
        stream: AsyncIterator[bytes],
        content_type: str = "application/octet-stream",
    ) -> str:
        target_path = self._base_dir / key
        target_path.parent.mkdir(parents=True, exist_ok=True)

        with target_path.open("wb") as f:
            async for chunk in stream:
                f.write(chunk)

        normalized_key = key.replace("\\", "/")
        return f"{self._base_url}/storage/{normalized_key}"

    async def delete_object(self, key: str) -> None:
        target_path = self._base_dir / key
        if target_path.exists() and target_path.is_file():
            target_path.unlink()

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        normalized_key = key.replace("\\", "/")
        return f"{self._base_url}/storage/{normalized_key}"

    # Alias methods for convenience & backwards compatibility
    async def save_file(
        self,
        content: bytes,
        filename: str,
        folder: str = "resumes",
    ) -> str:
        safe_name = f"{uuid4()}_{Path(filename).name}"
        clean_folder = folder.strip("/\\").replace("..", "")
        key = f"{clean_folder}/{safe_name}"
        return await self.upload_bytes(key=key, data=content)

    async def upload_file(
        self,
        file_data: bytes,
        destination_key: str,
        content_type: str | None = None,
    ) -> str:
        return await self.upload_bytes(
            key=destination_key,
            data=file_data,
            content_type=content_type or "application/octet-stream",
        )

    async def delete_file(self, file_key: str) -> bool:
        await self.delete_object(file_key)
        return True

    async def generate_presigned_url(
        self,
        file_key: str,
        expiration_seconds: int = 3600,
    ) -> str:
        return await self.get_presigned_url(file_key, expires_in=expiration_seconds)
