from dataclasses import dataclass, field
from datetime import datetime

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AssetRepository
from ...domain.services import AccessPolicyService


@dataclass
class ScrapAssetCommand(Command):
    asset_id: GenericUUID = field(metadata={"description": "資產ID"})
    reason: str = field(metadata={"description": "原因"})
    scrap_date: datetime = field(metadata={"description": "報廢日期"})


@eam_module.register_handler(ScrapAssetCommand)
async def scrap_asset(
    command: ScrapAssetCommand,
    asset_repository: AssetRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
):
    asset = await access_policy_service.can_dispose_asset(command.asset_id, current_user.id)
    asset.scrap(command.reason, command.scrap_date)
    await asset_repository.persist(asset)
