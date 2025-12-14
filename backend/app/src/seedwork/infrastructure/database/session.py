from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import database_settings

from .event import *  # noqa: F403

engine = create_engine(str(database_settings.SQLALCHEMY_DATABASE_URI))


def get_session() -> Generator[Session, None, None]:
    with Session(engine, expire_on_commit=False) as session:
        yield session
