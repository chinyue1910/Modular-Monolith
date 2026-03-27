from ...domain.entities import Node
from ...domain.repositories import DeviceRepository, NodeRepository, PlantRepository
from ..dtos import NodeDto
from .device import DeviceAssembler


class NodeAssembler:
    def __init__(
        self,
        node_repository: NodeRepository,
        plant_repository: PlantRepository,
        device_repository: DeviceRepository,
        device_assembler: DeviceAssembler,
    ):
        self._node_repository: NodeRepository = node_repository
        self._plant_repository: PlantRepository = plant_repository
        self._device_repository: DeviceRepository = device_repository
        self._device_assembler: DeviceAssembler = device_assembler

    async def to_dto(self, node: Node) -> NodeDto:
        plant = await self._plant_repository.get_by_id(node.plant_id)
        nodes = await self._node_repository.get_by_ids(node.node_ids)
        devices = await self._device_repository.get_by_ids(node.device_ids)

        return NodeDto(
            id=node.id,
            name=node.name,
            plant_id=node.plant_id,
            plant_name=plant.name if plant else None,
            nodes=[await self.to_dto(node) for node in nodes],
            devices=[await self._device_assembler.to_dto(device) for device in devices],
            creator=node.creator.name if node.creator else None,
        )
