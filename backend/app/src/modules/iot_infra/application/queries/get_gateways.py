from dataclasses import dataclass, asdict

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import GatewayRepository
from ...domain.services import AccessPolicyService
from ..dtos import GatewayDto


@dataclass
class GetGatewaysQuery(Query[list[GatewayDto]]):
    plant_id: GenericUUID


@iot_infra_module.handler(GetGatewaysQuery)
async def get_gateways(
    query: GetGatewaysQuery,
    pagination: PaginationQuery | None,
    gateway_repository: GatewayRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[GatewayDto] | tuple[int, list[GatewayDto]]:
    current_user = await oauth2_provider.get_current_user()
    await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )

    if pagination is None:
        gateways = await gateway_repository.get_by_plant_id(query.plant_id)
        return [GatewayDto(**asdict(gateway)) for gateway in gateways]

    total, gateways = await gateway_repository.get_by_plant_id(
        query.plant_id, page=pagination.page, size=pagination.size
    )
    return total, [GatewayDto(**asdict(gateway)) for gateway in gateways]
