from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import AssetSoldDto


@dataclass(kw_only=True)
class GetAssetSoldQuery(Query[AssetSoldDto]):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(GetAssetSoldQuery)
async def get_asset_sold(
    query: GetAssetSoldQuery,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> AssetSoldDto:
    asset = await access_policy_service.can_access_asset(query.asset_id, current_user.id)
    if asset.sold_event is None:
        raise ApplicationException("資產未出售", status_code=400)

    return AssetSoldDto(
        id=asset.id,
        name=asset.name,
        sale_date=asset.sold_event.sale_date,
        price=asset.sold_event.price.amount,
        buyer=asset.sold_event.buyer,
        reason=asset.sold_event.reason,
    )
