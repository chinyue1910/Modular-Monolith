from dataclasses import dataclass, field
from datetime import date

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AssetStatus
from ..assemblers import AssetAssembler
from ..dtos import AssetDto


@dataclass(kw_only=True)
class GetPlantAssetsQuery(Query[list[AssetDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區"})
    asset_type_id: GenericUUID | None = field(default=None, metadata={"description": "資產類別"})
    custodian_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "保管人"}
    )
    status: AssetStatus | None = field(default=None, metadata={"description": "狀態"})
    purchase_start_date: date | None = field(default=None, metadata={"description": "購置日期"})
    purchase_end_date: date | None = field(default=None, metadata={"description": "購置日期"})
    search: str | None = field(default=None, metadata={"description": "搜尋"})


@eam_module.register_handler(GetPlantAssetsQuery)
async def get_plant_assets(
    query: GetPlantAssetsQuery,
    pagination: PaginationQuery | None,
    asset_repository: AssetRepository,
    asset_assembler: AssetAssembler,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[AssetDto] | tuple[int, list[AssetDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(query.plant_id, current_user.id)

    if pagination is None:
        assets = (
            await asset_repository.get_by_plant_id(
                plant_id=query.plant_id,
                asset_type_id=query.asset_type_id,
                custodian_ids=query.custodian_ids,
                status=query.status,
                purchase_start_date=query.purchase_start_date,
                purchase_end_date=query.purchase_end_date,
                search=query.search,
            )
            if query.plant_id
            else await asset_repository.get_by_user_id(
                user_id=current_user.id,
                asset_type_id=query.asset_type_id,
                custodian_ids=query.custodian_ids,
                status=query.status,
                purchase_start_date=query.purchase_start_date,
                purchase_end_date=query.purchase_end_date,
                search=query.search,
            )
        )
        return [await asset_assembler.to_dto(asset) for asset in assets]

    total, assets = (
        await asset_repository.get_by_plant_id(
            plant_id=query.plant_id,
            asset_type_id=query.asset_type_id,
            custodian_ids=query.custodian_ids,
            status=query.status,
            purchase_start_date=query.purchase_start_date,
            purchase_end_date=query.purchase_end_date,
            page=pagination.page,
            size=pagination.size,
            search=query.search,
        )
        if query.plant_id
        else await asset_repository.get_by_user_id(
            user_id=current_user.id,
            asset_type_id=query.asset_type_id,
            custodian_ids=query.custodian_ids,
            status=query.status,
            purchase_start_date=query.purchase_start_date,
            purchase_end_date=query.purchase_end_date,
            page=pagination.page,
            size=pagination.size,
            search=query.search,
        )
    )
    return (
        total,
        [await asset_assembler.to_dto(asset) for asset in assets],
    )
