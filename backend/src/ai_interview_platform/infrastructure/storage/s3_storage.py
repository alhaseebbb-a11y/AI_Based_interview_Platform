from collections.abc import AsyncIterator

import boto3
from botocore.exceptions import ClientError

from ai_interview_platform.domain.interfaces.storage import ObjectStorage
from ai_interview_platform.infrastructure.config.settings import Settings


class S3ObjectStorage(ObjectStorage):
    """AWS S3 implementation that streams uploads without buffering entire files."""

    def __init__(self, settings: Settings) -> None:
        self._bucket = settings.aws_s3_bucket
        self._client = boto3.client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id or None,
            aws_secret_access_key=settings.aws_secret_access_key or None,
            region_name=settings.aws_region,
        )

    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str,
    ) -> str:
        self._client.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        return self._build_object_url(key)

    async def upload_stream(
        self,
        key: str,
        stream: AsyncIterator[bytes],
        content_type: str,
    ) -> str:
        multipart = self._client.create_multipart_upload(
            Bucket=self._bucket,
            Key=key,
            ContentType=content_type,
        )
        upload_id = multipart["UploadId"]
        parts: list[dict[str, str | int]] = []
        part_number = 1

        try:
            async for chunk in stream:
                if not chunk:
                    continue
                response = self._client.upload_part(
                    Bucket=self._bucket,
                    Key=key,
                    PartNumber=part_number,
                    UploadId=upload_id,
                    Body=chunk,
                )
                parts.append(
                    {
                        "ETag": response["ETag"],
                        "PartNumber": part_number,
                    }
                )
                part_number += 1

            if not parts:
                self._client.abort_multipart_upload(
                    Bucket=self._bucket,
                    Key=key,
                    UploadId=upload_id,
                )
                raise ValueError("Upload stream contained no data.")

            self._client.complete_multipart_upload(
                Bucket=self._bucket,
                Key=key,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},
            )
        except Exception:
            self._client.abort_multipart_upload(
                Bucket=self._bucket,
                Key=key,
                UploadId=upload_id,
            )
            raise

        return self._build_object_url(key)

    async def delete_object(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=key)

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=expires_in,
        )

    def _build_object_url(self, key: str) -> str:
        region = self._client.meta.region_name
        return f"https://{self._bucket}.s3.{region}.amazonaws.com/{key}"
