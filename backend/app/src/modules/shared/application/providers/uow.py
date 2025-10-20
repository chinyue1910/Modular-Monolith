from abc import ABC, abstractmethod


class UnitOfWorkProvider(ABC):
    @abstractmethod
    async def __aenter__(self) -> "UnitOfWorkProvider":
        raise NotImplementedError()

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError()
