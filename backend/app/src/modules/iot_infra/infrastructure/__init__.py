from typing import Annotated

from fastapi import Depends

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.infrastructure.database import DataBaseSession, get_generic_session

from ..application.assemblers import (
    DeviceAssembler,
    GatewayAssembler,
    NodeAssembler,
    PlantAssembler,
    ScadaAssembler,
    SensorTagAssembler,
)
from ..application.services import RawDataService
from ..domain.repositories import (
    DeviceRepository,
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    SensorTagRepository,
)
from ..domain.services import AccessPolicyService
from .repositories import (
    SqlAlchemyDeviceRepository,
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemySensorTagRepository,
)
from .services import TimeSeriesService


@iot_infra_module.register_dependency(GatewayRepository)
async def get_gateway_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyGatewayRepository:
    return SqlAlchemyGatewayRepository(session.connection)


@iot_infra_module.register_dependency(DeviceRepository)
async def get_device_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyDeviceRepository:
    return SqlAlchemyDeviceRepository(session.connection)


@iot_infra_module.register_dependency(NodeRepository)
async def get_node_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyNodeRepository:
    return SqlAlchemyNodeRepository(session.connection)


@iot_infra_module.register_dependency(PlantRepository)
async def get_plant_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session.connection)


@iot_infra_module.register_dependency(ScadaRepository)
async def get_scada_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyScadaRepository:
    return SqlAlchemyScadaRepository(session.connection)


@iot_infra_module.register_dependency(ScadaModuleRepository)
async def get_scada_module_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyScadaModuleRepository:
    return SqlAlchemyScadaModuleRepository(session.connection)


@iot_infra_module.register_dependency(SensorTagRepository)
async def get_sensor_tag_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemySensorTagRepository:
    return SqlAlchemySensorTagRepository(session.connection)


@iot_infra_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    device_repository: Annotated[DeviceRepository, Depends(get_device_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    scada_repository: Annotated[ScadaRepository, Depends(get_scada_repository)],
    sensor_tag_repository: Annotated[SensorTagRepository, Depends(get_sensor_tag_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        gateway_repository=gateway_repository,
        node_repository=node_repository,
        device_repository=device_repository,
        plant_repository=plant_repository,
        scada_repository=scada_repository,
        sensor_tag_repository=sensor_tag_repository,
    )


@iot_infra_module.register_dependency(PlantAssembler)
async def get_plant_assembler() -> PlantAssembler:
    return PlantAssembler()


@iot_infra_module.register_dependency(GatewayAssembler)
async def get_gateway_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> GatewayAssembler:
    return GatewayAssembler(plant_repository=plant_repository)


@iot_infra_module.register_dependency(ScadaAssembler)
async def get_scada_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> ScadaAssembler:
    return ScadaAssembler(plant_repository=plant_repository)


@iot_infra_module.register_dependency(SensorTagAssembler)
async def get_sensor_tag_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
) -> SensorTagAssembler:
    return SensorTagAssembler(
        plant_repository=plant_repository, gateway_repository=gateway_repository
    )


@iot_infra_module.register_dependency(DeviceAssembler)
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


@iot_infra_module.register_dependency(NodeAssembler)
async def get_node_assembler(
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> NodeAssembler:
    return NodeAssembler(node_repository=node_repository, plant_repository=plant_repository)


@iot_infra_module.register_dependency(RawDataService)
async def get_raw_data_service(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> TimeSeriesService:
    return TimeSeriesService(session=session.connection)
