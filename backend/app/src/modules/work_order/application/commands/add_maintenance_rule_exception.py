from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import WorkOrderStatus


@dataclass(kw_only=True)
class AddMaintenanceRuleExceptionCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "The ID of the work order"})
    info: str = field(metadata={"description": "特例資訊"})
    device_id: GenericUUID = field(metadata={"description": "特例相關設備"})
    dispatched_at: datetime = field(metadata={"description": "特例派工時間"})
    is_cancelled: bool = field(default=False, metadata={"description": "是否取消這次排程"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    def __post_init__(self):
        if self.dispatched_at < datetime.now() - timedelta(seconds=1):
            raise ValueError("dispatched_at must be after current time")


@work_order_module.register_handler(AddMaintenanceRuleExceptionCommand)
async def add_maintenance_rule_exception(
    command: AddMaintenanceRuleExceptionCommand,
    access_policy_service: AccessPolicyService,
    maintenance_rule_repository: MaintenanceRuleRepository,
    current_user: CurrentUser,
):
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=current_user.id,
    )

    if work_order.status != WorkOrderStatus.scheduled:
        raise ApplicationException("work_order must be scheduled")

    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=work_order.maintenance_rule_id,
        current_user_id=current_user.id,
    )

    assert work_order.created_event is not None

    maintenance_rule.add_exception_onduplicate_key_update(
        recurrence_at=work_order.created_event.occurred_on,
        info=command.info,
        device_id=command.device_id,
        dispatched_at=command.dispatched_at,
        is_cancelled=command.is_cancelled,
        remark=command.remark,
    )
    await maintenance_rule_repository.persist(maintenance_rule)
