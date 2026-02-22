from datetime import datetime

from src.modules.alarm.domain.events import AlertRecordAcknowledgedEvent
from src.modules.work_order.application import work_order_module

from ...domain.entities import MaintenanceRule
from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import MaintenanceRuleReviewService
from ...domain.value_objects import WorkOrderType


@work_order_module.register_handler(AlertRecordAcknowledgedEvent)
async def alert_record_acknowledged(
    event: AlertRecordAcknowledgedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    maintenance_rule_review_service: MaintenanceRuleReviewService,
) -> None:
    if not event.create_work_order:
        return

    for sensor_tag_name, device_id in event.trigger_sensor_tag_and_device_ids.items():
        assert event.created_by_id is not None

        maintenance_rule = MaintenanceRule.create(
            work_order_type=WorkOrderType.incident,
            device_id=device_id,
            title=f"告警代號 {event.code}",
            info=event.message,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            remark=f"感測點位 {sensor_tag_name}",
        )
        await maintenance_rule_review_service.process_submission_approval(
            maintenance_rule=maintenance_rule,
            current_user_id=event.created_by_id,
        )
        await maintenance_rule_repository.add(maintenance_rule)
