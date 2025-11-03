from abc import ABC, abstractmethod

from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.application.providers import SingletonABCMeta


class StorageProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        raise NotImplementedError()

    @abstractmethod
    def get_file(self, bucket: str, file_path: str) -> FileObject:
        raise NotImplementedError()

    @abstractmethod
    def upload_file(self, bucket: str, file: FileObject, object_name: str) -> None:
        raise NotImplementedError()
