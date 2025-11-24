from typing import Annotated

from fastapi import Depends

from .application.assemblers import (
    SensorTagAssembler,
    NodeAssembler,
    GatewayAssembler,
    PlantAssembler,
    ScadaAssembler,
    DeviceAssembler,
)
from .domain.repositories import (
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    SensorTagRepository,
    DeviceRepository,
)
from .domain.services import AccessPolicyService
from .infrastructure.repositories import (
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemySensorTagRepository,
    SqlAlchemyDeviceRepository,
)
from src.seedwork.infrastructure.database import SessionDep


async def get_gateway_repository(session: SessionDep) -> SqlAlchemyGatewayRepository:
    return SqlAlchemyGatewayRepository(session)


async def get_node_repository(session: SessionDep) -> SqlAlchemyNodeRepository:
    return SqlAlchemyNodeRepository(session)


async def get_plant_repository(session: SessionDep) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


async def get_scada_repository(session: SessionDep) -> SqlAlchemyScadaRepository:
    return SqlAlchemyScadaRepository(session)


async def get_scada_module_repository(session: SessionDep) -> SqlAlchemyScadaModuleRepository:
    return SqlAlchemyScadaModuleRepository(session)


async def get_sensor_tag_repository(session: SessionDep) -> SqlAlchemySensorTagRepository:
    return SqlAlchemySensorTagRepository(session)


async def get_device_repository(session: SessionDep) -> SqlAlchemyDeviceRepository:
    return SqlAlchemyDeviceRepository(session)


async def get_access_policy_service(
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    scada_repository: Annotated[ScadaRepository, Depends(get_scada_repository)],
    sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
    device_repository: Annotated[DeviceRepository, Depends(get_device_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        gateway_repository=gateway_repository,
        node_repository=node_repository,
        plant_repository=plant_repository,
        scada_repository=scada_repository,
        sensor_tag_repository=sensor_tag_repository,
        device_repository=device_repository,
    )


async def get_plant_assembler() -> PlantAssembler:
    return PlantAssembler()


async def get_gateway_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> GatewayAssembler:
    return GatewayAssembler(plant_repository=plant_repository)


async def get_scada_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> ScadaAssembler:
    return ScadaAssembler(plant_repository=plant_repository)


async def get_sensor_tag_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
) -> SensorTagAssembler:
    return SensorTagAssembler(
        plant_repository=plant_repository, gateway_repository=gateway_repository
    )


async def get_device_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    device_repository: Annotated[DeviceRepository, Depends(get_device_repository)],
    sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
    sensor_tag_assembler: Annotated[SensorTagAssembler, Depends(get_sensor_tag_assembler)],
) -> DeviceAssembler:
    return DeviceAssembler(
        plant_repository=plant_repository,
        device_repository=device_repository,
        sensor_tag_repository=sensor_tag_repository,
        sensor_tag_assembler=sensor_tag_assembler,
    )


async def get_node_assembler(
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    device_repository: Annotated[DeviceRepository, Depends(get_device_repository)],
    device_assembler: Annotated[DeviceAssembler, Depends(get_device_assembler)],
) -> NodeAssembler:
    return NodeAssembler(
        node_repository=node_repository,
        plant_repository=plant_repository,
        device_repository=device_repository,
        device_assembler=device_assembler,
    )


class IotInfraModule:
    def __init__(
        self,
        gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
        node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
        plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
        scada_repository: Annotated[ScadaRepository, Depends(get_scada_repository)],
        scada_module_repository: Annotated[
            ScadaModuleRepository, Depends(get_scada_module_repository)
        ],
        sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
        device_repository: Annotated[DeviceRepository, Depends(get_device_repository)],
        access_policy_service: Annotated[AccessPolicyService, Depends(get_access_policy_service)],
        plant_assembler: Annotated[PlantAssembler, Depends(get_plant_assembler)],
        gateway_assembler: Annotated[GatewayAssembler, Depends(get_gateway_assembler)],
        sensor_tag_assembler: Annotated[SensorTagAssembler, Depends(get_sensor_tag_assembler)],
        node_assembler: Annotated[NodeAssembler, Depends(get_node_assembler)],
        scada_assembler: Annotated[ScadaAssembler, Depends(get_scada_assembler)],
        device_assembler: Annotated[DeviceAssembler, Depends(get_device_assembler)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            PlantAssembler: plant_assembler,
            GatewayAssembler: gateway_assembler,
            NodeAssembler: node_assembler,
            ScadaAssembler: scada_assembler,
            SensorTagAssembler: sensor_tag_assembler,
            DeviceAssembler: device_assembler,
            GatewayRepository: gateway_repository,
            NodeRepository: node_repository,
            PlantRepository: plant_repository,
            ScadaRepository: scada_repository,
            ScadaModuleRepository: scada_module_repository,
            SensorTagRepository: sensor_tag_repository,
            DeviceRepository: device_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


IotInfraModuleDep = Annotated[IotInfraModule, Depends(IotInfraModule)]
