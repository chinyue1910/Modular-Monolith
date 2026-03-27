from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.repositories import CustodianRepository
from ..dtos import AssetScrappedDto


@dataclass(kw_only=True)
class GetAssetScrappedQuery(Query[AssetScrappedDto]):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(GetAssetScrappedQuery)
async def get_asset_scrapped(
    query: GetAssetScrappedQuery,
    access_policy_service: AccessPolicyService,
    custodian_repository: CustodianRepository,
    current_user: CurrentUser,
) -> AssetScrappedDto:
    asset = await access_policy_service.can_access_asset(query.asset_id, current_user.id)
    if asset.scrapped_event is None:
        raise ApplicationException("資產未報廢", status_code=400)

    assert asset.scrapped_event.created_by_id is not None
    scrapper = await custodian_repository.get_by_id(asset.scrapped_event.created_by_id)

    return AssetScrappedDto(
        id=asset.id,
        name=asset.name,
        scrap_date=asset.scrapped_event.scrap_date,
        reason=asset.scrapped_event.reason,
        scrapper=scrapper.name if scrapper else None,
    )
