from pydantic import BaseModel

from src.seedwork.domain.value_objects import GenericUUID


class AreaInfo(BaseModel):
    id: GenericUUID
    name: str


class AreaKwhUsage(AreaInfo):
    kwh: float
