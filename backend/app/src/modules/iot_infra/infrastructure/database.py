from sqlalchemy import MetaData

from src.seedwork.infrastructure.database import Base


class IotInfraBase(Base):
    __abstract__ = True
    
    metadata = MetaData(schema="iot_infra")
