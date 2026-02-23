from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.entities import Condition
from ...domain.repositories import AlertRuleRepository, PlantRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AlertSeverity, ConditionStrategy
from ..dtos import AlertRuleFormulaDto


@dataclass(kw_only=True)
class UpdateAlertRuleCommand(Command):
    alert_rule_id: GenericUUID = field(metadata={"description": "警報規則 ID"})
    name: str = field(metadata={"description": "警報名稱"})
    code: str = field(metadata={"description": "警報代碼"})
    message: str = field(metadata={"description": "警報訊息"})
    alert_severity: AlertSeverity = field(metadata={"description": "警報嚴重程度"})
    active: bool = field(metadata={"description": "是否啟用"})
    auto_create_work_order: bool = field(metadata={"description": "是否自動建立事故工單"})
    condition_strategy: ConditionStrategy = field(metadata={"description": "條件策略"})
    required_consecutive_occurrences: int = field(metadata={"description": "連續發生次數"})
    delay_between_notifications: int = field(metadata={"description": "通知間隔"})
    formulas: list[AlertRuleFormulaDto] = field(metadata={"description": "條件公式"})
    conditions: list[Condition] = field(init=False, metadata={"description": "條件"})

    def __post_init__(self):
        self.conditions = [
            Condition.create(
                sensor_tag_id=formula.sensor_tag_id,
                evaluation_type=formula.evaluation_type,
                operator=formula.operator,
                value=formula.value,
                percentage=formula.percentage,
                offset=formula.offset,
            )
            for formula in self.formulas
        ]


@alarm_module.register_handler(UpdateAlertRuleCommand)
async def update_alert_rule(
    command: UpdateAlertRuleCommand,
    alert_rule_repository: AlertRuleRepository,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    alert_rule = await access_policy_service.can_access_alert_rule(
        alert_rule_id=command.alert_rule_id, current_user_id=current_user.id
    )

    assert (plant := await plant_repository.get_by_id(alert_rule.plant_id)) is not None

    if set([condition.sensor_tag.id for condition in command.conditions]) != set(
        [sensor_tag.id for sensor_tag in plant.sensor_tags]
    ):
        raise ValueError("Conditions must be related to the plant's sensor_tags")

    alert_rule.update_rule(
        name=command.name,
        code=command.code,
        message=command.message,
        alert_severity=command.alert_severity,
        auto_create_work_order=command.auto_create_work_order,
    )
    if command.active:
        alert_rule.enable_rule()
    else:
        alert_rule.disable_rule()
    alert_rule.update_condition_strategy(
        condition_strategy=command.condition_strategy, conditions=command.conditions
    )
    alert_rule.update_notification_policy(
        required_consecutive_occurrences=command.required_consecutive_occurrences,
        delay_between_notifications=command.delay_between_notifications,
    )
    await alert_rule_repository.persist(alert_rule)
