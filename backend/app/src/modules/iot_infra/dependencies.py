from typing import Annotated

from fastapi import Depends

from .application.assemblers import (
    ScadaAssembler,
    TagAssembler,
    NodeAssembler,
    PlantAssembler,
    GatewayAssembler,
)
from .domain.repositories import (
    GatewayRepository,
    NodeRepository,
    PlantRepository,
    ScadaModuleRepository,
    ScadaRepository,
    TagRepository,
    UserRepository,
)
from .domain.services import AccessPolicyService
from .infrastructure.assemblers import (
    ScadaAssemblerFactory,
    TagAssemblerFactory,
    NodeAssemblerFactory,
    PlantAssemblerFactory,
    GatewayAssemblerFactory,
)
from .infrastructure.repositories import (
    SqlAlchemyGatewayRepository,
    SqlAlchemyNodeRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyScadaModuleRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemyTagRepository,
    SqlAlchemyUserRepository,
)
from .infrastructure.services import AccessPolicy


class IotInfraModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(AccessPolicy)],
        gateway_assembler: Annotated[GatewayAssembler, Depends(GatewayAssemblerFactory)],
        node_assembler: Annotated[NodeAssembler, Depends(NodeAssemblerFactory)],
        plant_assembler: Annotated[PlantAssembler, Depends(PlantAssemblerFactory)],
        scada_assembler: Annotated[ScadaAssembler, Depends(ScadaAssemblerFactory)],
        tag_assembler: Annotated[TagAssembler, Depends(TagAssemblerFactory)],
        gateway_repository: Annotated[GatewayRepository, Depends(SqlAlchemyGatewayRepository)],
        node_repository: Annotated[NodeRepository, Depends(SqlAlchemyNodeRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
        scada_repository: Annotated[ScadaRepository, Depends(SqlAlchemyScadaRepository)],
        scada_module_repository: Annotated[
            ScadaModuleRepository, Depends(SqlAlchemyScadaModuleRepository)
        ],
        tag_repository: Annotated[TagRepository, Depends(SqlAlchemyTagRepository)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            GatewayAssembler: gateway_assembler,
            NodeAssembler: node_assembler,
            PlantAssembler: plant_assembler,
            ScadaAssembler: scada_assembler,
            TagAssembler: tag_assembler,
            GatewayRepository: gateway_repository,
            NodeRepository: node_repository,
            PlantRepository: plant_repository,
            ScadaRepository: scada_repository,
            ScadaModuleRepository: scada_module_repository,
            TagRepository: tag_repository,
            UserRepository: user_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


IotInfraModuleDep = Annotated[IotInfraModule, Depends(IotInfraModule)]
