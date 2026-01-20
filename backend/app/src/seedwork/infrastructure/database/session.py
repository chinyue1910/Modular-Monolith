from types import TracebackType
from typing import Any, Protocol, override, runtime_checkable
from collections.abc import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import database_settings

from .event import *  # noqa: F403

engine = create_engine(str(database_settings.SQLALCHEMY_DATABASE_URI))


@runtime_checkable
class DataBaseSession(Protocol):
    @property
    def connection(self) -> Any: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...

    def close(self) -> None: ...

    def __aenter__(self) -> "DataBaseSession":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()


class SqlAlchemySession(DataBaseSession):
    def __init__(self, session: Session) -> None:
        self._session: Session = session

    @property
    @override
    def connection(self) -> Session:
        return self._session

    @override
    def commit(self) -> None:
        self._session.commit()

    @override
    def rollback(self) -> None:
        self._session.rollback()

    @override
    def close(self) -> None:
        self._session.close()


async def get_generic_session() -> AsyncGenerator[DataBaseSession, None]:
    match database_settings.DATABASE_TYPE:
        case "postgres":
            with Session(engine, expire_on_commit=False) as session:
                yield SqlAlchemySession(session)
        case "mongodb":
            pass
