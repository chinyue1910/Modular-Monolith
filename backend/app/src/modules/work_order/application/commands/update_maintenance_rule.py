from dataclasses import dataclass, field
from datetime import date, time

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import EndRuleType, IntervalUnit


@dataclass(kw_only=True)
class UpdateMaintenanceRuleCommand(Command):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    title: str = field(metadata={"description": "維護規則名稱"})
    info: str = field(metadata={"description": "工單內容"})
    start_at: date = field(metadata={"description": "開始時間"})
    dispatched_at: time = field(metadata={"description": "派工時間"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    remark: str | None = field(metadata={"description": "備註"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | date | None = field(default=None, metadata={"description": "結束規則值"})

    def __post_init__(self):
        if self.start_at < date.today():
            raise ValueError("start_at must be today or later")


@work_order_module.add_command_handler(UpdateMaintenanceRuleCommand)
async def update_maintenance_rule(
    command: UpdateMaintenanceRuleCommand,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None
    _ = await access_policy_service.can_access_device(
        device_id=command.device_id, current_user_id=command.trigger_by_id
    )
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=command.maintenance_rule_id, current_user_id=command.trigger_by_id
    )
    maintenance_rule.update(
        title=command.title,
        info=command.info,
        start_at=command.start_at,
        dispatched_at=command.dispatched_at,
        remark=command.remark,
        device_id=command.device_id,
        recurrence_period=command.recurrence_period,
        recurrence_unit=command.recurrence_unit,
        end_rule_type=command.end_rule_type,
        end_rule_value=command.end_rule_value,
        current_user_id=command.trigger_by_id,
    )
    await maintenance_rule_repository.persist(maintenance_rule)
