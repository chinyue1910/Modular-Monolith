from datetime import datetime

from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Device, InstantCache, MaintenanceRule, Plant, WorkOrder
from .events import InstantCacheWaitForNotificationEvent
from .repositories import (
    InstantCacheRepository,
    MaintenanceRuleRepository,
    PlantRepository,
    UserRepository,
    WorkOrderRepository,
)
from .rules import OnlyUnderReviewMaintenanceRuleCanBeApprovedRule
from .value_objects import WorkOrderType


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        work_order_repository: WorkOrderRepository,
        maintenance_rule_repository: MaintenanceRuleRepository,
        instant_cache_repository: InstantCacheRepository,
    ):
        self._plant_repository: PlantRepository = plant_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._instant_cache_repository: InstantCacheRepository = instant_cache_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        plant = next((plant for plant in plants if plant.id == plant_id), None)
        if not plant:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant

    async def can_access_device(
        self, device_id: GenericUUID, current_user_id: GenericUUID
    ) -> Device:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        devcie = next(
            (device for plant in plants for device in plant.devices if device.id == device_id), None
        )
        if not devcie:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=device_id
            )

        return devcie

    async def can_access_work_order(
        self,
        work_order_id: GenericUUID,
        current_user_id: GenericUUID,
        materialized: bool = False,
    ) -> WorkOrder:
        work_orders = await self._work_order_repository.get_by_user_id(current_user_id)

        work_order = next(
            (work_order for work_order in work_orders if work_order.id == work_order_id), None
        )
        if work_order is not None:
            return work_order

        if not materialized:
            raise EntityNotFoundException(
                repository_name=self._work_order_repository.__class__.__name__,
                entity_id=work_order_id,
            )

        instant_cache = await self.can_access_instant_cache(work_order_id, current_user_id)

        maintenance_rule = await self.can_access_maintenance_rule(
            instant_cache.maintenance_rule_id, current_user_id
        )

        work_order = WorkOrder.create(
            maintenance_rule_id=instant_cache.maintenance_rule_id,
            work_order_type=maintenance_rule.work_order_type,
            device_id=instant_cache.device.id,
            info=instant_cache.info,
            dispatched_at=instant_cache.dispatched_at,
            remark=instant_cache.remark,
        )

        return work_order

    async def can_access_maintenance_rule(
        self, maintenance_rule_id: GenericUUID, current_user_id: GenericUUID
    ) -> MaintenanceRule:
        maintenance_rules = await self._maintenance_rule_repository.get_by_user_id(current_user_id)

        maintenance_rule = next(
            (
                maintenance_rule
                for maintenance_rule in maintenance_rules
                if maintenance_rule.id == maintenance_rule_id
            ),
            None,
        )
        if not maintenance_rule:
            raise EntityNotFoundException(
                repository_name=self._maintenance_rule_repository.__class__.__name__,
                entity_id=maintenance_rule_id,
            )

        return maintenance_rule

    async def can_access_instant_cache(
        self, instant_cache_id: GenericUUID, current_user_id: GenericUUID
    ) -> InstantCache:
        instant_caches = await self._instant_cache_repository.get_by_user_id(current_user_id)

        instant_cache = next(
            (
                instant_cache
                for instant_cache in instant_caches
                if instant_cache.id == instant_cache_id
            ),
            None,
        )
        if not instant_cache:
            raise EntityNotFoundException(
                repository_name=self._instant_cache_repository.__class__.__name__,
                entity_id=instant_cache_id,
            )

        return instant_cache


class MaintenanceRuleReviewService(DomainService):
    MANAGER_PERMISSION: str = "maintenance_rule_check.approve_maintenance_rule"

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
        current_user_permissions: list[str],
    ) -> bool:
        if MaintenanceRuleReviewService.MANAGER_PERMISSION in current_user_permissions:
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

        if not self._should_auto_approve(
            maintenance_rule=maintenance_rule, current_user_permissions=user.permissions
        ):
            return

        maintenance_rule.approve()
        await self._maintenance_rule_repository.persist(maintenance_rule)


class InstantCacheNotificationService(DomainService):
    def __init__(
        self,
        instant_cache_repository: InstantCacheRepository,
        maintenance_rule_repository: MaintenanceRuleRepository,
        plant_repository: PlantRepository,
    ):
        self._instant_cache_repository: InstantCacheRepository = instant_cache_repository
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._plant_repository: PlantRepository = plant_repository

    async def _schedule_notification(
        self, maintenance_rule: MaintenanceRule, instant_cache: InstantCache
    ) -> None:
        if (
            plant := await self._plant_repository.get_by_device_id(maintenance_rule.device.id)
        ) is None:
            return

        if not plant.notification.dispatch_notify:
            return

        if (
            eta := instant_cache.dispatched_at - plant.notification.dispatch_notify.delta
        ) < datetime.now():
            return

        instant_cache.register_event(
            InstantCacheWaitForNotificationEvent(
                aggregate_id=instant_cache.id,
                aggregate_type=InstantCache.__class__.__name__,
                event_type=InstantCacheWaitForNotificationEvent.__name__,
                occurred_on=instant_cache.timestamp.updated_at,
                eta=eta,
            )
        )

    async def create_instant_cache(
        self,
        maintenance_rule: MaintenanceRule,
        recurrence_at: datetime,
    ) -> None:
        instant_cache = InstantCache.create(
            recurrence_at=recurrence_at,
            device_id=maintenance_rule.device.id,
            dispatched_at=recurrence_at,
            info=maintenance_rule.info.info,
            maintenance_rule_id=maintenance_rule.id,
            remark=maintenance_rule.info.remark,
        )
        await self._schedule_notification(maintenance_rule, instant_cache)
        await self._instant_cache_repository.add(instant_cache)

    async def update_instant_cache(
        self,
        instant_cache: InstantCache,
        device_id: GenericUUID,
        dispatched_at: datetime,
        info: str,
        remark: str | None = None,
    ) -> None:
        instant_cache.update(device_id, dispatched_at, info, remark)

        if (
            maintenance_rule := await self._maintenance_rule_repository.get_by_id(
                instant_cache.maintenance_rule_id
            )
        ) is not None:
            await self._schedule_notification(maintenance_rule, instant_cache)

        await self._instant_cache_repository.persist(instant_cache)
