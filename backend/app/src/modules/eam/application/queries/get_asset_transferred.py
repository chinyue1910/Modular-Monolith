from dataclasses import dataclass, field
from typing import Literal
from src.modules.eam.application import eam_module
from src.seedwork.application.queries import Query
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.repositories import CustodianRepository
from ...domain.events import AssetTransferAcceptedEvent, AssetTransferredEvent
from ..dtos import AssetTransferredDto


@dataclass(kw_only=True)
class GetAssetTransferredQuery(Query[list[AssetTransferredDto]]):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})


@eam_module.register_handler(GetAssetTransferredQuery)
async def get_asset_transferred(
    query: GetAssetTransferredQuery,
    access_policy_service: AccessPolicyService,
    custodian_repository: CustodianRepository,
    current_user: CurrentUser,
) -> list[AssetTransferredDto]:
    asset = await access_policy_service.can_access_asset(query.asset_id, current_user.id)
    if asset.scrapped_event is None:
        raise ApplicationException("資產未報廢", status_code=400)

    custodian_mapping = {
        custodian.id: custodian.name for custodian in await custodian_repository.get_all()
    }

    transferred_events_mapping: dict[
        GenericUUID,
        dict[
            Literal["original", "accepted"],
            AssetTransferredEvent | AssetTransferAcceptedEvent | None,
        ],
    ] = {
        event.transaction_id: {"original": event, "accepted": None}
        for event in asset.transferred_events
    }

    for event in asset.accepted_events:
        transferred_events_mapping[event.transaction_id]["accepted"] = event

    return [
        AssetTransferredDto(
            id=asset.id,
            code=asset.code,
            name=asset.name,
            original_custodian=custodian_mapping[event["original"].original_custodian_id],
            new_custodian=custodian_mapping[event["original"].new_custodian_id],
            begin_at=event["original"].occurred_on,
            completed_at=event["accepted"].occurred_on,
        )
        for event in transferred_events_mapping.values()
        if isinstance(event["original"], AssetTransferredEvent) and event["accepted"] is not None
    ]
