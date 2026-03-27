from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from .creator import Creator


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str = field(metadata={"description": "Node name"})

    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    parent_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the parent node"}
    )
    node_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of child node IDs"}
    )
    device_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of device IDs"}
    )
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def sync(self, node_ids: list[GenericUUID], device_ids: list[GenericUUID]) -> None:
        self.node_ids = node_ids
        self.device_ids = device_ids

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        node_ids: list[GenericUUID],
        device_ids: list[GenericUUID],
    ) -> "Node":
        node = Node(name=name, plant_id=plant_id, node_ids=node_ids, device_ids=device_ids)
        return node
