import secrets
from typing import BinaryIO
from io import BytesIO

from minio import Minio
from minio.commonconfig import ENABLED, Filter
from minio.lifecycleconfig import Expiration, LifecycleConfig, Rule

from ...application.providers import StorageProvider


class MinioStorageProvider(StorageProvider):
    def __init__(
        self, endpoint: str, access_key: str, secret_key: str, secure: bool = False
    ) -> None:
        self._client = Minio(
            endpoint=endpoint, access_key=access_key, secret_key=secret_key, secure=secure
        )

    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        if not self._client.bucket_exists(bucket_name=bucket):
            self._client.make_bucket(bucket_name=bucket)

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

    def get_file(self, bucket: str, file_path: str) -> BinaryIO:
        response = self._client.get_object(bucket_name=bucket, object_name=file_path)
        data = response.read()
        response.close()
        response.release_conn()
        return BytesIO(data)

    def upload_file(
        self,
        bucket: str,
        file: BinaryIO,
        object_name: str,
        content_type: str = "application/octet-stream",
    ) -> None:
        if not self._client.bucket_exists(bucket_name=bucket):
            self._client.make_bucket(bucket_name=bucket)

        self._client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=file,
            length=-1,
            content_type=content_type,
        )
