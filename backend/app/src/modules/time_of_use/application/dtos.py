from dataclasses import dataclass

from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class NodeDto:
    id: GenericUUID
    name: str


@dataclass(kw_only=True)
class TariffDto:
    id: GenericUUID
    name: str
