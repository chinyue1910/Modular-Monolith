from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService
from ..assemblers import GatewayAssembler
from ..dtos import GatewayDto


@dataclass
class GetPlantGatewaysQuery(Query[list[GatewayDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter gateways"}
    )


@iot_infra_module.add_query_handler(GetPlantGatewaysQuery)
async def get_plant_gateways(
    query: GetPlantGatewaysQuery,
    pagination: PaginationQuery | None,
    gateway_repository: GatewayRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    gateway_assembler: GatewayAssembler,
) -> list[GatewayDto] | tuple[int, list[GatewayDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        gateways = (
            await gateway_repository.get_by_plant_id(query.plant_id)
            if query.plant_id
            else await gateway_repository.get_by_user_id(current_user.id)
        )
        return [await gateway_assembler.to_dto(gateway) for gateway in gateways]

    total, gateways = (
        await gateway_repository.get_by_plant_id(
            query.plant_id, page=pagination.page, size=pagination.size
        )
        if query.plant_id
        else await gateway_repository.get_by_user_id(
            current_user.id, page=pagination.page, size=pagination.size
        )
    )
    return total, [await gateway_assembler.to_dto(gateway) for gateway in gateways]
