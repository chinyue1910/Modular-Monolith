from dataclasses import dataclass, field
from datetime import datetime

from src.modules.eam.application import eam_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID, CurrentUser

from ...domain.services import AccessPolicyService
from ...domain.repositories import AssetRepository


@dataclass
class UpdateAssetCommand(Command):
    code: str = field(metadata={"description": "來源編號"})
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別"})
    name: str = field(metadata={"description": "名稱"})
    depository_id: GenericUUID = field(metadata={"description": "存放位置"})
    useful_life: int = field(metadata={"description": "使用年限"})
    vendor: str | None = field(default=None, metadata={"description": "廠商"})
    model: str | None = field(default=None, metadata={"description": "型號"})
    serial_number: str | None = field(default=None, metadata={"description": "序號"})
    manufactured_date: datetime | None = field(default=None, metadata={"description": "製造日期"})
    purchase_date: datetime | None = field(default=None, metadata={"description": "購買日期"})
    purchase_price: float | None = field(default=None, metadata={"description": "購買價格"})
    longitude: float | None = field(default=None, metadata={"description": "經度"})
    latitude: float | None = field(default=None, metadata={"description": "緯度"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})

    def __post_init__(self):
        if self.useful_life <= 0:
            raise ApplicationException("使用年限必須大於 0")


@eam_module.register_handler(UpdateAssetCommand)
async def update_asset(
    access_policy_service: AccessPolicyService,
    command: UpdateAssetCommand,
    asset_repository: AssetRepository,
    current_user: CurrentUser,
):
    asset = await access_policy_service.can_access_asset(command.id, current_user.id)

    if asset.code != command.code and await asset_repository.get_by_code(command.code) is not None:
        raise ApplicationException("資產編號已存在。", 400)

    if asset.depository.id != command.depository_id:
        _ = await access_policy_service.can_access_depository(
            command.depository_id, current_user.id
        )
        _ = await access_policy_service.can_access_depository(
            command.depository_id, asset.custodian_id
        )

    asset.update(
        code=command.code,
        asset_type_id=command.asset_type_id,
        name=command.name,
        depository_id=command.depository_id,
        useful_life=command.useful_life,
        vendor=command.vendor,
        model=command.model,
        serial_number=command.serial_number,
        manufactured_date=command.manufactured_date,
        purchase_date=command.purchase_date,
        purchase_price=command.purchase_price,
        longitude=command.longitude,
        latitude=command.latitude,
        remark=command.remark,
        picture_ids=command.picture_ids,
    )
    await asset_repository.persist(asset)
