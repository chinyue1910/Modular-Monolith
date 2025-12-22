from dataclasses import dataclass, field
from datetime import datetime, time

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import MaintenanceRule
from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService, MaintenanceRuleReviewService
from ...domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType, WorkOrderType


@dataclass(kw_only=True)
class CreateMaintenanceRuleCommand(Command):
    title: str = field(metadata={"description": "維護規則名稱"})
    info: str = field(metadata={"description": "工單內容"})
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatched_at: time = field(metadata={"description": "派工時間"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    recurrence_type: RecurrenceType | None = field(metadata={"description": "重複規則類型"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | datetime | None = field(
        default=None, metadata={"description": "結束規則值"}
    )

    def __post_init__(self):
        match self.recurrence_type:
            case RecurrenceType.interval_days:
                if not self.recurrence_period or not self.recurrence_unit:
                    raise ValueError(
                        "IntervalDaysRule requires recurrence_period and recurrence_unit"
                    )
            case RecurrenceType.running_hours:
                if not isinstance(self.recurrence_period, int):
                    raise ValueError("RunningHoursRule requires recurrence_period as hours (int)")
            case _:
                pass

        match self.end_rule_type:
            case EndRuleType.times:
                if not isinstance(self.end_rule_value, int):
                    raise ValueError("TimesEndRule requires end_rule_value as times (int)")
            case EndRuleType.until:
                if not isinstance(self.end_rule_value, datetime):
                    raise ValueError("UntilEndRule requires end_rule_value as until (datetime)")
            case _:
                pass


@work_order_module.add_command_handler(CreateMaintenanceRuleCommand)
async def create_maintenance_rule(
    command: CreateMaintenanceRuleCommand,
    access_policy_service: AccessPolicyService,
    maintenance_rule_review_service: MaintenanceRuleReviewService,
    oauth2_provider: OAuth2Provider,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    _ = await access_policy_service.can_access_device(
        device_id=command.device_id, current_user_id=current_user.id
    )
    maintenance_rule = MaintenanceRule.create(
        work_order_type=command.work_order_type,
        device_id=command.device_id,
        title=command.title,
        info=command.info,
        start_at=command.start_at,
        dispatched_at=command.dispatched_at,
        remark=command.remark,
        recurrence_type=command.recurrence_type,
        recurrence_period=command.recurrence_period,
        recurrence_unit=command.recurrence_unit,
        end_rule_type=command.end_rule_type,
        end_rule_value=command.end_rule_value,
    )
    await maintenance_rule_review_service.process_submission_approval(
        maintenance_rule=maintenance_rule,
        current_user_id=current_user.id,
        current_user_permissions=current_user.permissions,
    )
    await maintenance_rule_repository.add(maintenance_rule)
