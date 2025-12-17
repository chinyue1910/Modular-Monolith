from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ...models import WorkOrder as WorkOrderModel
from ....domain.entities import WorkOrder as WorkOrderEntity
from ....domain.repositories import WorkOrderRepository
from ....domain.entities import Device as DeviceEntity


class SqlAlchemyWorkOrderRepository(
    WorkOrderRepository, SqlAlchemyGenericRepository[WorkOrderEntity, WorkOrderModel]
):
    orm_model: type[WorkOrderModel] = WorkOrderModel
