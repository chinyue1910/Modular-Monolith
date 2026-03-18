from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Document


class DocumentRepository(GenericRepository[Document], ABC):
    @overload
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Document]: ...

    @overload
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Document]]: ...

    @abstractmethod
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Document] | tuple[int, list[Document]]:
        raise NotImplementedError()
