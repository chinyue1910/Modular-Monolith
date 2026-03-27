from dataclasses import dataclass, field

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import CustodianRepository
from ...domain.services import AccessPolicyService
from ..dtos import CustodianDto


@dataclass(kw_only=True)
class GetAssetRecipientQuery(Query[list[CustodianDto]]):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(GetAssetRecipientQuery)
async def get_asset_recipient(
    query: GetAssetRecipientQuery,
    access_policy_service: AccessPolicyService,
    custodian_repository: CustodianRepository,
    current_user: CurrentUser,
) -> list[CustodianDto]:
    asset = await access_policy_service.can_access_asset(query.asset_id, current_user.id)
    custodians = await custodian_repository.get_by_depository_id(asset.depository.id)
    return [CustodianDto(id=custodian.id, name=custodian.name) for custodian in custodians]
