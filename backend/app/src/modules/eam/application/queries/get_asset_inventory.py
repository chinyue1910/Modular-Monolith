from dataclasses import dataclass, field
from datetime import date, datetime

from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.repositories import CustodianRepository
from ..dtos import AssetInventoryDto


@dataclass(kw_only=True)
class GetAssetInventoryQuery(Query[list[AssetInventoryDto]]):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})
    stocktaker_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "盤點人ID"}
    )
    start_at: datetime | None = field(init=False, metadata={"description": "開始時間"})
    end_at: datetime | None = field(init=False, metadata={"description": "結束時間"})

    def __post_init__(self):
        if self.start_date is not None:
            self.start_at = datetime.combine(self.start_date, datetime.min.time())
        if self.end_date is not None:
            self.end_at = datetime.combine(self.end_date, datetime.max.time())


@eam_module.register_handler(GetAssetInventoryQuery)
async def get_asset_inventory(
    query: GetAssetInventoryQuery,
    access_policy_service: AccessPolicyService,
    custodian_repository: CustodianRepository,
    current_user: CurrentUser,
) -> list[AssetInventoryDto]:
    asset = await access_policy_service.can_access_asset(query.asset_id, current_user.id)
    stocktakers = await custodian_repository.get_by_ids(
        [inventory_record.stocktaker_id for inventory_record in asset.inventory_records]
    )
    stocktakers_mapping = {stocktaker.id: stocktaker.name for stocktaker in stocktakers}

    if query.start_at is not None:
        asset.inventory_records = [
            inventory_record
            for inventory_record in asset.inventory_records
            if inventory_record.completed_at is not None
            and query.start_at <= inventory_record.completed_at
        ]

    if query.end_at is not None:
        asset.inventory_records = [
            inventory_record
            for inventory_record in asset.inventory_records
            if inventory_record.completed_at is not None
            and inventory_record.completed_at <= query.end_at
        ]

    if query.stocktaker_ids is not None:
        asset.inventory_records = [
            inventory_record
            for inventory_record in asset.inventory_records
            if inventory_record.stocktaker_id in query.stocktaker_ids
        ]

    return [
        AssetInventoryDto(
            id=inventory_record.id,
            name=asset.name,
            inventory_id=inventory_record.inventory_id,
            status=inventory_record.status,
            completed_at=inventory_record.completed_at,
            stocktaker=stocktakers_mapping.get(inventory_record.stocktaker_id),
            depository=inventory_record.depository.name,
        )
        for inventory_record in asset.inventory_records
    ]
