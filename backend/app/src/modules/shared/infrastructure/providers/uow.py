from ...application.providers import UnitOfWorkProvider
from src.seedwork.infrastructure.database import SessionDep


class UnitOfWork(UnitOfWorkProvider):
    def __init__(self, session: SessionDep) -> None:
        self._session = session

    async def __aenter__(self) -> "UnitOfWorkProvider":
        self._session.begin()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type:
            await self.rollback()
        else:
            await self.commit()

    async def commit(self) -> None:
        self._session.commit()

    async def rollback(self) -> None:
        self._session.rollback()
