from src.seedwork.domain.entities import Entity, AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID
from dataclasses import dataclass, Field


@dataclass(kw_only=True)
class Tariff(Entity):
    pass


@dataclass(kw_only=True)
class TimeOfUse(AggregateRoot):
    version: str = Field(default="1.0")
