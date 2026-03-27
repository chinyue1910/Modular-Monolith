from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Plant, Gateway, SensorTag, Scada, Node, Device
from .repositories import (
    PlantRepository,
    GatewayRepository,
    SensorTagRepository,
    ScadaRepository,
    NodeRepository,
    DeviceRepository,
)
from src.seedwork.domain.exceptions import EntityNotFoundException


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        gateway_repository: GatewayRepository,
        sensor_tag_repository: SensorTagRepository,
        scada_repository: ScadaRepository,
        node_repository: NodeRepository,
        device_repository: DeviceRepository,
    ):
        self._plant_repository: PlantRepository = plant_repository
        self._gateway_repository: GatewayRepository = gateway_repository
        self._sensor_tag_repository: SensorTagRepository = sensor_tag_repository
        self._scada_repository: ScadaRepository = scada_repository
        self._node_repository: NodeRepository = node_repository
        self._device_repository: DeviceRepository = device_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (plant := next((plant for plant in plants if plant.id == plant_id), None)) is None:
            raise EntityNotFoundException(
                self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant

    async def can_access_gateway(
        self, gateway_id: GenericUUID, current_user_id: GenericUUID
    ) -> Gateway:
        gateways = await self._gateway_repository.get_by_user_id(current_user_id)

        if (
            gateway := next((gateway for gateway in gateways if gateway.id == gateway_id), None)
        ) is None:
            raise EntityNotFoundException(
                self._gateway_repository.__class__.__name__, entity_id=gateway_id
            )

        return gateway

    async def can_access_sensor_tag(
        self, sensor_tag_id: GenericUUID, current_user_id: GenericUUID
    ) -> SensorTag:
        sensor_tags = await self._sensor_tag_repository.get_by_user_id(current_user_id)

        if (
            sensor_tag := next(
                (sensor_tag for sensor_tag in sensor_tags if sensor_tag.id == sensor_tag_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                self._sensor_tag_repository.__class__.__name__, entity_id=sensor_tag_id
            )

        return sensor_tag

    async def can_access_scada(self, scada_id: GenericUUID, current_user_id: GenericUUID) -> Scada:
        scadas = await self._scada_repository.get_by_user_id(current_user_id)

        if (scada := next((scada for scada in scadas if scada.id == scada_id), None)) is None:
            raise EntityNotFoundException(
                self._scada_repository.__class__.__name__, entity_id=scada_id
            )

        return scada

    async def can_access_device(
        self, device_id: GenericUUID, current_user_id: GenericUUID
    ) -> Device:
        devices = await self._device_repository.get_by_user_id(current_user_id)

        if (device := next((device for device in devices if device.id == device_id), None)) is None:
            raise EntityNotFoundException(
                self._node_repository.__class__.__name__, entity_id=device_id
            )

        return device

    async def can_access_node(self, node_id: GenericUUID, current_user_id: GenericUUID) -> Node:
        nodes = await self._node_repository.get_by_user_id(current_user_id)

        if (node := next((node for node in nodes if node.id == node_id), None)) is None:
            raise EntityNotFoundException(
                self._node_repository.__class__.__name__, entity_id=node_id
            )

        return node
