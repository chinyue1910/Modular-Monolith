from sqlalchemy import MetaData

from src.seedwork.infrastructure.database import Base


class IdentityBase(Base):
    __abstract__ = True

    metadata = MetaData(schema="identity")
