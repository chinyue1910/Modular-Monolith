from typing import Annotated

from fastapi import Depends

from .application.assemblers import (
    TagAssembler,
    NodeAssembler,
    GatewayAssembler,
    PlantAssembler,
    ScadaAssembler,
)
from .domain.repositories import (
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    TagRepository,
)
from .domain.services import AccessPolicyService
from .infrastructure.repositories import (
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemyTagRepository,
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


async def get_tag_repository(session: SessionDep) -> SqlAlchemyTagRepository:
    return SqlAlchemyTagRepository(session)


async def get_access_policy_service(
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    scada_repository: Annotated[ScadaRepository, Depends(get_scada_repository)],
    tag_repository: Annotated[TagRepository, Depends(get_tag_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        gateway_repository=gateway_repository,
        node_repository=node_repository,
        plant_repository=plant_repository,
        scada_repository=scada_repository,
        tag_repository=tag_repository,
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


async def get_tag_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    gateway_repository: Annotated[GatewayRepository, Depends(get_gateway_repository)],
) -> TagAssembler:
    return TagAssembler(plant_repository=plant_repository, gateway_repository=gateway_repository)


async def get_node_assembler(
    node_repository: Annotated[NodeRepository, Depends(get_node_repository)],
    tag_repository: Annotated[TagRepository, Depends(get_tag_repository)],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    tag_assembler: Annotated[TagAssembler, Depends(get_tag_assembler)],
) -> NodeAssembler:
    return NodeAssembler(
        node_repository=node_repository,
        tag_repository=tag_repository,
        plant_repository=plant_repository,
        tag_assembler=tag_assembler,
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
        tag_repository: Annotated[TagRepository, Depends(get_tag_repository)],
        access_policy_service: Annotated[AccessPolicyService, Depends(get_access_policy_service)],
        plant_assembler: Annotated[PlantAssembler, Depends(get_plant_assembler)],
        gateway_assembler: Annotated[GatewayAssembler, Depends(get_gateway_assembler)],
        tag_assembler: Annotated[TagAssembler, Depends(get_tag_assembler)],
        node_assembler: Annotated[NodeAssembler, Depends(get_node_assembler)],
        scada_assembler: Annotated[ScadaAssembler, Depends(get_scada_assembler)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            PlantAssembler: plant_assembler,
            GatewayAssembler: gateway_assembler,
            NodeAssembler: node_assembler,
            ScadaAssembler: scada_assembler,
            TagAssembler: tag_assembler,
            GatewayRepository: gateway_repository,
            NodeRepository: node_repository,
            PlantRepository: plant_repository,
            ScadaRepository: scada_repository,
            ScadaModuleRepository: scada_module_repository,
            TagRepository: tag_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


IotInfraModuleDep = Annotated[IotInfraModule, Depends(IotInfraModule)]
