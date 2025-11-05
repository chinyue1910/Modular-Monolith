from sqlalchemy import MetaData

from src.seedwork.infrastructure.database import Base


class ThirdPartyBase(Base):
    __abstract__ = True

    metadata = MetaData(schema="third_party")
