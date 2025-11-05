from sqlalchemy import MetaData

from src.seedwork.infrastructure.database import Base


class AuthenticationBase(Base):
    __abstract__ = True

    metadata = MetaData(schema="authentication")
