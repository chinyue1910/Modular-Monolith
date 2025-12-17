from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Device, MaintainRule, Plant, WorkOrder
from .repositories import MaintainRuleRepository, PlantRepository, WorkOrderRepository
from .rules import (
    DeviceMustBeAccessibleByCurrentUserRule,
    MaintainRuleMustBeAccessibleByCurrentUserRule,
    OnlyUnderReviewMaintainRuleCanBeApprovedRule,
    PlantMustBeAccessibleByCurrentUserRule,
    WorkOrderMustBeAccessibleByCurrentUserRule,
)
from .value_objects import WorkOrderType


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        work_order_repository: WorkOrderRepository,
        maintain_rule_repository: MaintainRuleRepository,
    ):
        self._plant_repository: PlantRepository = plant_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._maintain_rule_repository: MaintainRuleRepository = maintain_rule_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)
        self.check_rule(
            PlantMustBeAccessibleByCurrentUserRule(
                plant_id=plant_id,
                plant_ids=[plant.id for plant in plants],
            )
        )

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
        self.check_rule(
            DeviceMustBeAccessibleByCurrentUserRule(
                device_id=device_id,
                device_ids=[device.id for plant in plants for device in plant.devices],
            )
        )

        devcie = next(
            (device for plant in plants for device in plant.devices if device.id == device_id), None
        )
        if not devcie:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=device_id
            )

        return devcie

    async def can_access_work_order(
        self, work_order_id: GenericUUID, current_user_id: GenericUUID
    ) -> WorkOrder:
        work_orders = await self._work_order_repository.get_by_user_id(current_user_id)
        self.check_rule(
            WorkOrderMustBeAccessibleByCurrentUserRule(
                work_order_id=work_order_id,
                work_order_ids=[work_order.id for work_order in work_orders],
            )
        )

        work_order = next(
            (work_order for work_order in work_orders if work_order.id == work_order_id), None
        )
        if not work_order:
            raise EntityNotFoundException(
                repository_name=self._work_order_repository.__class__.__name__,
                entity_id=work_order_id,
            )

        return work_order

    async def can_access_maintain_rule(
        self, maintain_rule_id: GenericUUID, current_user_id: GenericUUID
    ) -> MaintainRule:
        maintain_rules = await self._maintain_rule_repository.get_by_user_id(current_user_id)
        self.check_rule(
            MaintainRuleMustBeAccessibleByCurrentUserRule(
                maintain_rule_id=maintain_rule_id,
                maintain_rule_ids=[maintain_rule.id for maintain_rule in maintain_rules],
            )
        )

        maintain_rule = next(
            (
                maintain_rule
                for maintain_rule in maintain_rules
                if maintain_rule.id == maintain_rule_id
            ),
            None,
        )
        if not maintain_rule:
            raise EntityNotFoundException(
                repository_name=self._maintain_rule_repository.__class__.__name__,
                entity_id=maintain_rule_id,
            )

        return maintain_rule


class MaintainRuleReviewService(DomainService):
    MANAGER_PERMISSION: str = "maintain_rule_check.approve_maintain_rule"

    def __init__(
        self,
        maintain_rule_repository: MaintainRuleRepository,
        work_order_repository: WorkOrderRepository,
    ):
        self._maintain_rule_repository: MaintainRuleRepository = maintain_rule_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository

    def _should_auto_approve(
        self,
        maintain_rule: MaintainRule,
        current_user_permissions: list[str],
    ) -> bool:
        if MaintainRuleReviewService.MANAGER_PERMISSION in current_user_permissions:
            return True

        if maintain_rule.work_order_type == WorkOrderType.temporary:
            return True

        return False

    async def process_submission_approval(
        self,
        maintain_rule: MaintainRule,
        current_user_id: GenericUUID,
        current_user_permissions: list[str],
    ) -> None:
        self.check_rule(OnlyUnderReviewMaintainRuleCanBeApprovedRule(maintain_rule=maintain_rule))

        if not self._should_auto_approve(
            maintain_rule=maintain_rule, current_user_permissions=current_user_permissions
        ):
            return

        maintain_rule.approve(current_user_id=current_user_id)
        await self._maintain_rule_repository.persist(maintain_rule)
