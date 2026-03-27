from dataclasses import dataclass, field
from datetime import datetime

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository
from ...domain.services import AccessPolicyService


@dataclass
class SellAssetCommand(Command):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})
    reason: str = field(metadata={"description": "原因"})
    price: float = field(metadata={"description": "價格"})
    sale_date: datetime = field(metadata={"description": "出售日期"})
    buyer: str = field(metadata={"description": "買家"})


@eam_module.register_handler(SellAssetCommand)
async def sell_asset(
    command: SellAssetCommand,
    asset_repository: AssetRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
):
    asset = await access_policy_service.can_dispose_asset(command.asset_id, current_user.id)
    asset.sell(command.reason, command.price, command.sale_date, command.buyer)
    await asset_repository.persist(asset)
