import json
from datetime import datetime
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .events import WorkOrderCreatedEvent
from .entities import Device, MaintenanceRule, Plant, WorkOrder, AuditLog, User
from .repositories import (
    MaintenanceRuleRepository,
    PlantRepository,
    UserRepository,
    WorkOrderRepository,
)
from .rules import OnlyUnderReviewMaintenanceRuleCanBeApprovedRule
from .value_objects import WorkOrderInfo, WorkOrderStatus, WorkOrderType, ProcessLifeCycle


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        work_order_repository: WorkOrderRepository,
        maintenance_rule_repository: MaintenanceRuleRepository,
        cache_provider: CacheProvider,
    ):
        self._plant_repository: PlantRepository = plant_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._cache_provider: CacheProvider = cache_provider

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (plant := next((plant for plant in plants if plant.id == plant_id), None)) is None:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant

    async def can_access_device(
        self, device_id: GenericUUID, current_user_id: GenericUUID
    ) -> Device:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (
            device := next(
                (device for plant in plants for device in plant.devices if device.id == device_id),
                None,
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=device_id
            )

        return device

    async def can_access_work_order(
        self, work_order_id: GenericUUID, current_user_id: GenericUUID
    ) -> WorkOrder:
        if (cache_value := self._cache_provider.get(f"work_order:{work_order_id}")) is not None:
            cache_value = json.loads(cache_value)
            maintenance_rule = await self.can_access_maintenance_rule(
                maintenance_rule_id=GenericUUID(cache_value["maintenance_rule_id"]),
                current_user_id=current_user_id,
            )

            return WorkOrder(
                id=work_order_id,
                type=maintenance_rule.work_order_type,
                device=maintenance_rule.device,
                status=WorkOrderStatus.scheduled,
                info=WorkOrderInfo(
                    info=maintenance_rule.info.info,
                    remark=maintenance_rule.info.remark,
                ),
                process_life_cycle=ProcessLifeCycle(
                    dispatched_at=datetime.fromtimestamp(float(cache_value["dispatched_at"])),
                ),
                maintenance_rule_id=maintenance_rule.id,
                audit_logs=[
                    AuditLog(
                        event_type=WorkOrderCreatedEvent.__name__,
                        trigger_by_id=maintenance_rule.created_event.trigger_by_id
                        if maintenance_rule.created_event
                        else None,
                        trigger_name=maintenance_rule.created_event.trigger_name
                        if maintenance_rule.created_event
                        else None,
                        occurred_on=datetime.fromtimestamp(float(cache_value["recurrence_at"])),
                    )
                ],
            )

        work_orders = await self._work_order_repository.get_by_user_id(current_user_id)

        if (
            work_order := next(
                (work_order for work_order in work_orders if work_order.id == work_order_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._work_order_repository.__class__.__name__,
                entity_id=work_order_id,
            )

        return work_order

    async def can_access_maintenance_rule(
        self, maintenance_rule_id: GenericUUID, current_user_id: GenericUUID
    ) -> MaintenanceRule:
        maintenance_rules = await self._maintenance_rule_repository.get_by_user_id(current_user_id)

        if (
            maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.id == maintenance_rule_id
                ),
                None,
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._maintenance_rule_repository.__class__.__name__,
                entity_id=maintenance_rule_id,
            )

        return maintenance_rule


class MaintenanceRuleReviewService(DomainService):
    MANAGER_PERMISSION: str = "maintenance_review:review_maintenance_rule"

    def __init__(
        self,
        maintenance_rule_repository: MaintenanceRuleRepository,
        work_order_repository: WorkOrderRepository,
        user_repository: UserRepository,
    ):
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._user_repository: UserRepository = user_repository

    def _should_auto_approve(
        self,
        maintenance_rule: MaintenanceRule,
        current_user: User,
    ) -> bool:
        if current_user.has_permission(MaintenanceRuleReviewService.MANAGER_PERMISSION):
            return True

        if maintenance_rule.work_order_type == WorkOrderType.incident:
            return True

        return False

    async def process_submission_approval(
        self,
        maintenance_rule: MaintenanceRule,
        current_user_id: GenericUUID,
    ) -> None:
        self.check_rule(
            OnlyUnderReviewMaintenanceRuleCanBeApprovedRule(maintenance_rule=maintenance_rule)
        )

        if not (user := await self._user_repository.get_by_id(current_user_id)):
            raise EntityNotFoundException(
                repository_name=self._user_repository.__class__.__name__, entity_id=current_user_id
            )

        if not self._should_auto_approve(maintenance_rule=maintenance_rule, current_user=user):
            return

        maintenance_rule.approve()
