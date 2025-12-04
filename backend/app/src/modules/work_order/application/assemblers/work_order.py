from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import WorkOrder
from ...domain.repositories import WorkOrderRepository
from ..dtos import WorkOrderDto


class WorkOrderAssembler:
    def __init__(self, work_order_repository: WorkOrderRepository):
        self._work_order_repository = work_order_repository

    async def to_dto(self, work_order: WorkOrder) -> WorkOrderDto:
        if work_order is None:
            raise ApplicationException(detail="The provided work order is None.", status_code=400)

        return WorkOrderDto(
            **work_order.to_dict(include={"id", "type", "status"}),
            title=work_order.info.title,
            remark=work_order.info.remark,
            device_name=work_order.device.name,
            assignee_name=work_order.assignee.name if work_order.assignee else None,
            dispatch_time=work_order.schedule.dispatch_time,
            expect_completed_time=work_order.schedule.expect_completed_time,
            created_at=work_order.timestamp.created_at,
            completed_time=work_order.schedule.completed_time,
            cancelled_time=work_order.schedule.cancelled_time,
            is_overdue=work_order.is_overdue,
            creator=work_order.creator.name if work_order.creator else None,
        )
