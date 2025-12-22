from dataclasses import dataclass, field
from datetime import datetime

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ..services import InstantCacheService


@dataclass(kw_only=True)
class AddMaintenanceRuleExceptionCommand(Command):
    cache_work_order_id: GenericUUID = field(
        metadata={"description": "The ID of the maintenance rule"}
    )
    recurrence_at: datetime = field(metadata={"description": "排程派工時間"})
    info: str = field(metadata={"description": "特例資訊"})
    device_id: GenericUUID = field(metadata={"description": "特例相關設備"})
    dispatched_at: datetime = field(metadata={"description": "特例派工時間"})
    is_cancelled: bool = field(default=False, metadata={"description": "是否取消這次排程"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@iot_infra_module.add_command_handler(AddMaintenanceRuleExceptionCommand)
async def add_maintenance_rule_exception(
    command: AddMaintenanceRuleExceptionCommand,
    instant_cache_service: InstantCacheService,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    maintenance_rule_repository: MaintenanceRuleRepository,
):
    current_user = await oauth2_provider.get_current_user()
    cached_work_order = await instant_cache_service.can_access_work_order_cached(
        cache_work_order_id=command.cache_work_order_id,
        current_user_id=current_user.id,
    )

    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=cached_work_order.maintenance_rule_id,
        current_user_id=current_user.id,
    )

    maintenance_rule.add_exception_onduplicate_key_update(
        recurrence_at=command.recurrence_at,
        info=command.info,
        device_id=command.device_id,
        dispatched_at=command.dispatched_at,
        is_cancelled=command.is_cancelled,
        remark=command.remark,
    )
    await maintenance_rule_repository.persist(maintenance_rule)
