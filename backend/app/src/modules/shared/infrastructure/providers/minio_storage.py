import secrets
import io
from pathlib import Path

from minio import Minio
from minio.commonconfig import ENABLED, Filter
from minio.lifecycleconfig import Expiration, LifecycleConfig, Rule

from src.modules.shared.domain.value_objects import FileObject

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

    def get_file(self, bucket: str, file_path: str) -> FileObject:
        response = self._client.get_object(bucket_name=bucket, object_name=file_path)
        content = response.read()  # 小檔案可直接一次讀
        response.close()
        response.release_conn()

        return FileObject(
            stream=io.BytesIO(content),
            size=len(content),
            content_type=response.headers.get("Content-Type", "application/octet-stream"),
            filename=Path(file_path).name,
        )

    def upload_file(self, bucket: str, file: FileObject, object_name: str) -> None:
        if not self._client.bucket_exists(bucket_name=bucket):
            self._client.make_bucket(bucket_name=bucket)

        self._client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=io.BytesIO(file.to_bytes()),
            length=file.size,
            content_type=file.content_type,
        )
