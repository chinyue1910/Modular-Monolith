from abc import ABC, abstractmethod
from typing import BinaryIO

from src.seedwork.application.providers import SingletonABCMeta


class StorageProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        raise NotImplementedError()

    @abstractmethod
    def get_file(self, bucket: str, file_path: str) -> BinaryIO:
        raise NotImplementedError()

    @abstractmethod
    def upload_file(
        self,
        bucket: str,
        file: BinaryIO,
        object_name: str,
        content_type: str = "application/octet-stream",
    ) -> None:
        raise NotImplementedError()
