from pathlib import Path

import pytest

from ai_interview_platform.infrastructure.storage.local_storage import LocalStorage


@pytest.mark.asyncio
async def test_local_storage_upload_and_delete(tmp_path: Path) -> None:
    storage = LocalStorage(base_dir=str(tmp_path), base_url="http://localhost:8000")

    file_key = "resumes/test_resume.pdf"
    content = b"PDF dummy content"

    url = await storage.upload_bytes(key=file_key, data=content)
    assert url == "http://localhost:8000/storage/resumes/test_resume.pdf"

    saved_file = tmp_path / "resumes" / "test_resume.pdf"
    assert saved_file.exists()
    assert saved_file.read_bytes() == content

    presigned_url = await storage.get_presigned_url(file_key)
    assert presigned_url == "http://localhost:8000/storage/resumes/test_resume.pdf"

    await storage.delete_object(file_key)
    assert not saved_file.exists()
