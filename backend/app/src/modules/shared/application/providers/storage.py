from abc import ABC, abstractmethod
from typing import IO

from src.seedwork.application.providers import SingletonABCMeta


class StorageProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def bucket_exists(self, bucket: str) -> bool:
        raise NotImplementedError()

    @abstractmethod
    def make_bucket(self, bucket: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        raise NotImplementedError()

    @abstractmethod
    def get_file(self, bucket: str, file_path: str) -> IO[bytes]:
        raise NotImplementedError()

    @abstractmethod
    def upload_file(
        self,
        bucket: str,
        file: IO[bytes],
        object_name: str,
        content_type: str = "application/octet-stream",
    ) -> str:
        raise NotImplementedError()
