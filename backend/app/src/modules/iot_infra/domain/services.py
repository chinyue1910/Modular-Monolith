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
from .rules import (
    PlantMustBeAccessibleByCurrentUserRule,
    GatewayMustBeAccessibleByCurrentUserRule,
    SensorTagMustBeAccessibleByCurrentUserRule,
    ScadaMustBeAccessibleByCurrentUserRule,
    NodeMustBeAccessibleByCurrentUserRule,
    DeviceMustBeAccessibleByCurrentUserRule,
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
        self._plant_repository = plant_repository
        self._gateway_repository = gateway_repository
        self._sensor_tag_repository = sensor_tag_repository
        self._scada_repository = scada_repository
        self._node_repository = node_repository
        self._device_repository = device_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)
        self.check_rule(
            PlantMustBeAccessibleByCurrentUserRule(
                plant_id=plant_id,
                plant_ids=[plant.id for plant in plants],
            )
        )

        plant = next((plant for plant in plants if plant.id == plant_id), None)
        if not plant:
            raise EntityNotFoundException(self._plant_repository, entity_id=plant_id)

        return plant

    async def can_access_gateway(
        self, gateway_id: GenericUUID, current_user_id: GenericUUID
    ) -> Gateway:
        gateways = await self._gateway_repository.get_by_user_id(current_user_id)
        self.check_rule(
            GatewayMustBeAccessibleByCurrentUserRule(
                gateway_id=gateway_id,
                gateway_ids=[gateway.id for gateway in gateways],
            )
        )

        gateway = next((gateway for gateway in gateways if gateway.id == gateway_id), None)
        if not gateway:
            raise EntityNotFoundException(self._gateway_repository, entity_id=gateway_id)

        return gateway

    async def can_access_sensor_tag(
        self, sensor_tag_id: GenericUUID, current_user_id: GenericUUID
    ) -> SensorTag:
        sensor_tags = await self._sensor_tag_repository.get_by_user_id(current_user_id)
        self.check_rule(
            SensorTagMustBeAccessibleByCurrentUserRule(
                sensor_tag_id=sensor_tag_id,
                sensor_tag_ids=[sensor_tag.id for sensor_tag in sensor_tags],
            )
        )

        sensor_tag = next(
            (sensor_tag for sensor_tag in sensor_tags if sensor_tag.id == sensor_tag_id), None
        )
        if not sensor_tag:
            raise EntityNotFoundException(self._sensor_tag_repository, entity_id=sensor_tag_id)

        return sensor_tag

    async def can_access_scada(self, scada_id: GenericUUID, current_user_id: GenericUUID) -> Scada:
        scadas = await self._scada_repository.get_by_user_id(current_user_id)
        self.check_rule(
            ScadaMustBeAccessibleByCurrentUserRule(
                scada_id=scada_id,
                scada_ids=[scada.id for scada in scadas],
            )
        )

        scada = next((scada for scada in scadas if scada.id == scada_id), None)
        if not scada:
            raise EntityNotFoundException(self._scada_repository, entity_id=scada_id)

        return scada

    async def can_access_node(self, node_id: GenericUUID, current_user_id: GenericUUID) -> Node:
        nodes = await self._node_repository.get_by_user_id(current_user_id)
        self.check_rule(
            NodeMustBeAccessibleByCurrentUserRule(
                node_id=node_id,
                node_ids=[node.id for node in nodes],
            )
        )

        node = next((node for node in nodes if node.id == node_id), None)
        if not node:
            raise EntityNotFoundException(self._node_repository, entity_id=node_id)

        return node

    async def can_access_device(
        self, device_id: GenericUUID, current_user_id: GenericUUID
    ) -> Device:
        devices = await self._device_repository.get_by_user_id(current_user_id)
        self.check_rule(
            DeviceMustBeAccessibleByCurrentUserRule(
                device_id=device_id,
                device_ids=[device.id for device in devices],
            )
        )

        device = next((device for device in devices if device.id == device_id), None)
        if not device:
            raise EntityNotFoundException(self._device_repository, entity_id=device_id)

        return device
