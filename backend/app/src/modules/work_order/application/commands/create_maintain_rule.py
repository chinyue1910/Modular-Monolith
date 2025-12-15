from dataclasses import dataclass, field
from datetime import datetime, time

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import MaintainRule
from ...domain.repositories import MaintainRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType
from ..dtos import MaintainRuleExceptionDto


@dataclass(kw_only=True)
class CreateMaintainRuleCommand(Command):
    title: str = field(metadata={"description": "維護規則名稱"})
    info: str = field(metadata={"description": "工單內容"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatch_at: time = field(metadata={"description": "派工時間"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    recurrence_type: RecurrenceType | None = field(metadata={"description": "重複規則類型"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | datetime | None = field(
        default=None, metadata={"description": "結束規則值"}
    )
    exceptions: list[MaintainRuleExceptionDto] = field(
        default_factory=list, metadata={"description": "維護規則特例"}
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


@work_order_module.add_command_handler(CreateMaintainRuleCommand)
async def create_maintain_rule(
    command: CreateMaintainRuleCommand,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
    maintain_rule_repository: MaintainRuleRepository,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    _ = await access_policy_service.can_access_device(
        device_id=command.device_id, current_user_id=current_user.id
    )
    maintain_rule = MaintainRule.create(
        device_id=command.device_id,
        title=command.title,
        info=command.info,
        start_at=command.start_at,
        dispatch_at=command.dispatch_at,
        remark=command.remark,
        recurrence_type=command.recurrence_type,
        recurrence_period=command.recurrence_period,
        recurrence_unit=command.recurrence_unit,
        end_rule_type=command.end_rule_type,
        end_rule_value=command.end_rule_value,
        current_user_id=current_user.id,
    )
    for exception in command.exceptions:
        _ = await access_policy_service.can_access_device(
            device_id=exception.device_id, current_user_id=current_user.id
        )
        maintain_rule.add_exception(
            recurrence_at=exception.recurrence_at,
            info=exception.info,
            device_id=exception.device_id,
            dispatch_at=exception.dispatch_at,
            remark=exception.remark,
        )
    await maintain_rule_repository.add(maintain_rule)
