from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING, AsyncContextManager
import aioboto3
from botocore.exceptions import ClientError

if TYPE_CHECKING:
    from types_aiobotocore_s3 import S3Client

from docuflow.core.config import get_settings

class S3Storage:
    def __init__(
            self,
            *,
            endpoint_url: str,
            access_key: str,
            secret_key: str,
            region: str,
            bucket: str
    ) -> None:
        self._session = aioboto3.Session()
        self._endpoint_url = endpoint_url
        self._access_key = access_key
        self._secret_key = secret_key
        self._region = region
        self._bucket = bucket

    def _client(self)->AsyncContextManager[S3Client]:
        return self._session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
            region_name=self._region
        )

    async def ensure_bucket(self)-> None:
        async with self._client() as s3:
            try:
                await s3.head_bucket(Bucket=self._bucket)
            except ClientError:
                await s3.create_bucket(
                    Bucket=self._bucket,
                )

    async def delete(self, key: str) -> None:
        async with self._client() as s3:
            await s3.delete_object(Bucket=self._bucket, Key=key)


    async def put(self, key: str, data: bytes, content_type: str) -> None:
        async with self._client() as s3:
            await s3.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=data,
                ContentType=content_type
            )

    async def get(self, key: str) -> bytes:
        async with self._client() as s3:
            response = await s3.get_object(Bucket=self._bucket, Key=key)
            async with response["Body"] as stream:
                return await stream.read()



@lru_cache
def get_s3_storage() -> S3Storage:
    s = get_settings()
    return S3Storage(
        endpoint_url=s.s3_endpoint,
        access_key=s.s3_access_key,
        secret_key=s.s3_secret_key,
        bucket=s.s3_bucket,
        region=s.s3_region,
    )