from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.seedwork.infrastructure.database import get_session

from .application.assemblers import (
    DeviceAssembler,
    GatewayAssembler,
    NodeAssembler,
    PlantAssembler,
    ScadaAssembler,
    SensorTagAssembler,
)
from .domain.repositories import (
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    SensorTagRepository,
)
from .domain.services import AccessPolicyService
from .infrastructure.repositories import (
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemySensorTagRepository,
)
from src.seedwork.dependencies import CoreContainer


async def get_gateway_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyGatewayRepository:
    return SqlAlchemyGatewayRepository(session)


async def get_node_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyNodeRepository:
    return SqlAlchemyNodeRepository(session)


async def get_plant_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


async def get_scada_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyScadaRepository:
    return SqlAlchemyScadaRepository(session)


async def get_scada_module_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyScadaModuleRepository:
    return SqlAlchemyScadaModuleRepository(session)


async def get_sensor_tag_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemySensorTagRepository:
    return SqlAlchemySensorTagRepository(session)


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


async def get_node_assembler(
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> NodeAssembler:
    return NodeAssembler(node_repository=node_repository, plant_repository=plant_repository)


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                AccessPolicyService: Annotated[
                    AccessPolicyService, Depends(get_access_policy_service)
                ],
                PlantAssembler: Annotated[PlantAssembler, Depends(get_plant_assembler)],
                GatewayAssembler: Annotated[GatewayAssembler, Depends(get_gateway_assembler)],
                SensorTagAssembler: Annotated[
                    SensorTagAssembler, Depends(get_sensor_tag_assembler)
                ],
                NodeAssembler: Annotated[NodeAssembler, Depends(get_node_assembler)],
                ScadaAssembler: Annotated[ScadaAssembler, Depends(get_scada_assembler)],
                DeviceAssembler: Annotated[DeviceAssembler, Depends(get_device_assembler)],
                GatewayRepository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
                NodeRepository: Annotated[NodeRepository, Depends(get_node_repository)],
                PlantRepository: Annotated[PlantRepository, Depends(get_plant_repository)],
                ScadaRepository: Annotated[ScadaRepository, Depends(get_scada_repository)],
                ScadaModuleRepository: Annotated[
                    ScadaModuleRepository, Depends(get_scada_module_repository)
                ],
                SensorTagRepository: Annotated[
                    SensorTagRepository, Depends(get_sensor_tag_repository)
                ],
            }
        )
