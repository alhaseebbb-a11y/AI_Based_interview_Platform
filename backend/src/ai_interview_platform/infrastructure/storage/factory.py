from ai_interview_platform.domain.enums import StorageProvider
from ai_interview_platform.domain.interfaces.storage import ObjectStorage


from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.storage.azure_storage import AzureBlobStorage
from ai_interview_platform.infrastructure.storage.local_storage import LocalStorage
from ai_interview_platform.infrastructure.storage.s3_storage import S3ObjectStorage


def create_object_storage(settings: Settings) -> ObjectStorage:
    if settings.storage_provider == StorageProvider.LOCAL:
        return LocalStorage()
    if settings.storage_provider == StorageProvider.AZURE:
        return AzureBlobStorage(settings)
    return S3ObjectStorage(settings)
