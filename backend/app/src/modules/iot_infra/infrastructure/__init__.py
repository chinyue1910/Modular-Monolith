from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.infrastructure.database import get_session

from ..application.assemblers import (
    DeviceAssembler,
    GatewayAssembler,
    NodeAssembler,
    PlantAssembler,
    ScadaAssembler,
    SensorTagAssembler,
)
from ..domain.repositories import (
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    SensorTagRepository,
)
from ..domain.services import AccessPolicyService
from .repositories import (
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemySensorTagRepository,
)


@iot_infra_module.injectable(GatewayRepository)
async def get_gateway_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyGatewayRepository:
    return SqlAlchemyGatewayRepository(session)


@iot_infra_module.injectable(NodeRepository)
async def get_node_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyNodeRepository:
    return SqlAlchemyNodeRepository(session)


@iot_infra_module.injectable(PlantRepository)
async def get_plant_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


@iot_infra_module.injectable(ScadaRepository)
async def get_scada_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyScadaRepository:
    return SqlAlchemyScadaRepository(session)


@iot_infra_module.injectable(ScadaModuleRepository)
async def get_scada_module_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyScadaModuleRepository:
    return SqlAlchemyScadaModuleRepository(session)


@iot_infra_module.injectable(SensorTagRepository)
async def get_sensor_tag_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemySensorTagRepository:
    return SqlAlchemySensorTagRepository(session)


@iot_infra_module.injectable(AccessPolicyService)
async def get_access_policy_service(
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    scada_repository: Annotated[ScadaRepository, Depends(get_scada_repository)],
    sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        gateway_repository=gateway_repository,
        node_repository=node_repository,
        plant_repository=plant_repository,
        scada_repository=scada_repository,
        sensor_tag_repository=sensor_tag_repository,
    )


@iot_infra_module.injectable(PlantAssembler)
async def get_plant_assembler() -> PlantAssembler:
    return PlantAssembler()


@iot_infra_module.injectable(GatewayAssembler)
async def get_gateway_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> GatewayAssembler:
    return GatewayAssembler(plant_repository=plant_repository)


@iot_infra_module.injectable(ScadaAssembler)
async def get_scada_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> ScadaAssembler:
    return ScadaAssembler(plant_repository=plant_repository)


@iot_infra_module.injectable(SensorTagAssembler)
async def get_sensor_tag_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
) -> SensorTagAssembler:
    return SensorTagAssembler(
        plant_repository=plant_repository, gateway_repository=gateway_repository
    )


@iot_infra_module.injectable(DeviceAssembler)
async def get_device_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
    sensor_tag_assembler: Annotated[SensorTagAssembler, Depends(get_sensor_tag_assembler)],
) -> DeviceAssembler:
    return DeviceAssembler(
        plant_repository=plant_repository,
        node_repository=node_repository,
        sensor_tag_repository=sensor_tag_repository,
        sensor_tag_assembler=sensor_tag_assembler,
    )


@iot_infra_module.injectable(NodeAssembler)
async def get_node_assembler(
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> NodeAssembler:
    return NodeAssembler(node_repository=node_repository, plant_repository=plant_repository)
