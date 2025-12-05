from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot

from .device import Device


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    devices: list[Device] = field(
        default_factory=list, metadata={"description": "案場下的設備列表"}
    )
