from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AlertRecordRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class AcknowledgeAlertRecordCommand(Command):
    alert_record_id: GenericUUID = field(metadata={"description": "告警紀錄 ID"})
    message: str = field(metadata={"description": "確認訊息"})
    create_work_order: bool = field(metadata={"description": "是否建立事故工單"})


@alarm_module.register_handler(AcknowledgeAlertRecordCommand)
async def acknowledge_alert_record(
    command: AcknowledgeAlertRecordCommand,
    alert_record_repository: AlertRecordRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    alert_record = await access_policy_service.can_access_alert_record(
        alert_record_id=command.alert_record_id, current_user_id=current_user.id
    )
    alert_record.acknowledge(
        ack_by_id=current_user.id,
        create_work_order=command.create_work_order,
        message=command.message,
    )
    await alert_record_repository.persist(alert_record)
