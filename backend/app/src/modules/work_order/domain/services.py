from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Plant, WorkOrder, Device
from .repositories import PlantRepository, WorkOrderRepository
from .rules import (
    PlantMustBeAccessibleByCurrentUserRule,
    WorkOrderMustBeAccessibleByCurrentUserRule,
    DeviceMustBeAccessibleByCurrentUserRule,
)
from src.seedwork.domain.exceptions import EntityNotFoundException


class AccessPolicyService(DomainService):
    def __init__(
        self, plant_repository: PlantRepository, work_order_repository: WorkOrderRepository
    ):
        self._plant_repository = plant_repository
        self._work_order_repository = work_order_repository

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
            raise EntityNotFoundException(self._plant_repository, entity_id=plant_id)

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
            raise EntityNotFoundException(self._plant_repository, entity_id=device_id)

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
            raise EntityNotFoundException(self._work_order_repository, entity_id=work_order_id)

        return work_order
