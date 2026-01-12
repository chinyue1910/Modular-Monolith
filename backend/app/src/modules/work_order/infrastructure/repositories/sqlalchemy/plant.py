from typing import override

from sqlalchemy import and_, select

from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
)
from src.modules.identity.infrastructure.models import (
    User as UserModel,
)
from src.modules.iot_infra.infrastructure.models import Node as DeviceModel
from src.modules.iot_infra.infrastructure.models import (
    Plant as PlantModel,
)
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    Device as DeviceEntity,
)
from ....domain.entities import (
    Notification as NotificationEntity,
)
from ....domain.entities import (
    Plant as PlantEntity,
)
from ....domain.repositories import PlantRepository
from ....domain.value_objects import NotificationConfig
from ...models import WorkOrderNotification as WorkOrderNotificationModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[PlantEntity]:
        stmt = select(PlantModel).where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        )

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_device_id(self, device_id: GenericUUID) -> PlantEntity | None:
        stmt = select(PlantModel).where(PlantModel.nodes.any(DeviceModel.id == device_id))
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        stmt = select(PlantModel).where(PlantModel.id == entity.id)
        model = self._session.scalar(stmt)
        if model is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        model.work_order_notifications = [
            WorkOrderNotificationModel(
                id=GenericUUID(entity.notification.id.hex),
                email_notify=entity.notification.channels is not None
                and "email" in entity.notification.channels,
                line_notify=entity.notification.channels is not None
                and "line" in entity.notification.channels,
                reject_notify=entity.notification.reject_notify,
                dispatch_notify=entity.notification.dispatch_notify is not None,
                dispatch_offset_minutes=entity.notification.dispatch_notify.offset_minutes
                if entity.notification.dispatch_notify is not None
                else None,
                dispatch_notify_at=entity.notification.dispatch_notify.notify_at
                if entity.notification.dispatch_notify is not None
                else None,
                overdue_notify=entity.notification.overdue_notify is not None,
                overdue_offset_minutes=entity.notification.overdue_notify.offset_minutes
                if entity.notification.overdue_notify is not None
                else None,
                overdue_notify_at=entity.notification.overdue_notify.notify_at
                if entity.notification.overdue_notify is not None
                else None,
                cancel_notify=entity.notification.cancel_notify,
            )
        ]
        return model

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        work_order_notification = (
            model.work_order_notifications[0] if len(model.work_order_notifications) > 0 else None
        )

        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            devices=[
                DeviceEntity(id=GenericUUID(node.id.hex), name=node.name)
                for node in model.nodes
                if node.is_device
            ],
            notification=NotificationEntity(
                id=GenericUUID(work_order_notification.id.hex),
                channels=["email", "line"]
                if work_order_notification.email_notify and work_order_notification.line_notify
                else ["email"]
                if work_order_notification.email_notify
                else ["line"]
                if work_order_notification.line_notify
                else None,
                reject_notify=work_order_notification.reject_notify,
                dispatch_notify=NotificationConfig(
                    notify_at=work_order_notification.dispatch_notify_at,
                    offset_minutes=work_order_notification.dispatch_offset_minutes,
                )
                if work_order_notification.dispatch_notify
                and work_order_notification.dispatch_offset_minutes
                else None,
                overdue_notify=NotificationConfig(
                    notify_at=work_order_notification.overdue_notify_at,
                    offset_minutes=work_order_notification.overdue_offset_minutes,
                )
                if work_order_notification.overdue_notify
                and work_order_notification.overdue_offset_minutes
                else None,
                cancel_notify=work_order_notification.cancel_notify,
            )
            if work_order_notification
            else NotificationEntity(),
        )
