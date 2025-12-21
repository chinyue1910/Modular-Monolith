from dataclasses import dataclass, field
from datetime import datetime, time

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from ...domain.value_objects import EndRuleType, IntervalUnit
from ...domain.repositories import MaintainRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateMaintainRuleCommand(Command):
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    title: str = field(metadata={"description": "維護規則名稱"})
    info: str = field(metadata={"description": "工單內容"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatch_at: time = field(metadata={"description": "派工時間"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    remark: str | None = field(metadata={"description": "備註"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | datetime | None = field(
        default=None, metadata={"description": "結束規則值"}
    )


@work_order_module.add_command_handler(UpdateMaintainRuleCommand)
async def update_maintain_rule(
    command: UpdateMaintainRuleCommand,
    oauth2_provider: OAuth2Provider,
    maintain_rule_repository: MaintainRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    _ = await access_policy_service.can_access_device(
        device_id=command.device_id, current_user_id=current_user.id
    )
    maintain_rule = await access_policy_service.can_access_maintain_rule(
        maintain_rule_id=command.maintain_rule_id, current_user_id=current_user.id
    )
    maintain_rule.update(
        title=command.title,
        info=command.info,
        start_at=command.start_at,
        dispatch_at=command.dispatch_at,
        remark=command.remark,
        device_id=command.device_id,
        recurrence_period=command.recurrence_period,
        recurrence_unit=command.recurrence_unit,
        end_rule_type=command.end_rule_type,
        end_rule_value=command.end_rule_value,
        current_user_id=current_user.id,
    )
    await maintain_rule_repository.persist(maintain_rule)
