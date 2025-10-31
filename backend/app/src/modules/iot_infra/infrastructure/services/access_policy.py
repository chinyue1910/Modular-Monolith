from typing import Annotated

from fastapi import Depends

from ...domain.services import AccessPolicyService
from ...domain.repositories import (
    PlantRepository,
    GatewayRepository,
    TagRepository,
    ScadaRepository,
    NodeRepository,
)
from ..repositories import (
    SqlAlchemyPlantRepository,
    SqlAlchemyGatewayRepository,
    SqlAlchemyTagRepository,
    SqlAlchemyScadaRepository,
    SqlAlchemyNodeRepository,
)


class AccessPolicy(AccessPolicyService):
    def __init__(
        self,
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
        gateway_repository: Annotated[GatewayRepository, Depends(SqlAlchemyGatewayRepository)],
        tag_repository: Annotated[TagRepository, Depends(SqlAlchemyTagRepository)],
        scada_repository: Annotated[ScadaRepository, Depends(SqlAlchemyScadaRepository)],
        node_repository: Annotated[NodeRepository, Depends(SqlAlchemyNodeRepository)],
    ):
        super().__init__(
            plant_repository,
            gateway_repository,
            tag_repository,
            scada_repository,
            node_repository,
        )
