from ...application.providers import StorageProvider
from minio import Minio
import secrets
from minio.commonconfig import ENABLED, Filter
from minio.lifecycleconfig import Expiration, LifecycleConfig, Rule
import os
from typing import IO


class MinioStorageProvider(StorageProvider):
    def __init__(
        self, endpoint: str, access_key: str, secret_key: str, secure: bool = False
    ) -> None:
        self._client = Minio(
            endpoint=endpoint, access_key=access_key, secret_key=secret_key, secure=secure
        )

    def bucket_exists(self, bucket: str) -> bool:
        return self._client.bucket_exists(bucket_name=bucket)

    def make_bucket(self, bucket: str) -> None:
        self._client.make_bucket(bucket_name=bucket)

    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        self._client.set_bucket_lifecycle(
            bucket_name=bucket,
            config=LifecycleConfig(
                rules=[
                    Rule(
                        status=ENABLED,
                        rule_filter=Filter(prefix=""),
                        rule_id=secrets.token_urlsafe(32),
                        expiration=Expiration(days=days),
                    )
                ]
            ),
        )

    def get_file(self, bucket: str, file_path: str) -> IO[bytes]:
        response = self._client.get_object(bucket_name=bucket, object_name=file_path)
        return response

    def upload_file(
        self,
        bucket: str,
        file: IO[bytes],
        object_name: str,
        content_type: str = "application/octet-stream",
    ) -> None:
        self._client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=file,
            length=-1,
            content_type=content_type,
        )
