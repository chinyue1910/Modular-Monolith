from typing import override

from sqlalchemy import and_, select
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import SensorTag as SensorTagModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Notification as NotificationEntity
from ....domain.entities import Plant as PlantEntity
from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.repositories import PlantRepository
from ...models import AlarmNotification as AlarmNotificationModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[PlantModel]]:
        return select(PlantModel).options(
            selectinload(PlantModel.alarm_notifications),
            selectinload(PlantModel.sensor_tags).options(joinedload(SensorTagModel.device)),
        )

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[PlantEntity]:
        stmt = self._default_stmt.where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        )

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        assert (instance := self._session.get(PlantModel, entity.id)) is not None
        instance.alarm_notifications.clear()
        instance.alarm_notifications.extend(
            [
                AlarmNotificationModel(
                    id=GenericUUID(entity.notification.id.hex),
                    email_notify=entity.notification.channels is not None
                    and "email" in entity.notification.channels,
                    line_notify=entity.notification.channels is not None
                    and "line" in entity.notification.channels,
                )
            ]
        )
        return instance

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        alarm_notification = (
            model.alarm_notifications[0] if len(model.alarm_notifications) > 0 else None
        )

        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            sensor_tags=[
                SensorTagEntity(
                    id=GenericUUID(sensor_tag.id.hex),
                    name=sensor_tag.name,
                    device_id=GenericUUID(sensor_tag.device_id.hex)
                    if sensor_tag.device_id
                    else None,
                    device_name=sensor_tag.device.name,
                    data_type=sensor_tag.data_type,
                    topic=sensor_tag.topic,
                )
                for sensor_tag in model.sensor_tags
            ],
            notification=NotificationEntity(
                id=GenericUUID(alarm_notification.id.hex),
                channels=["email", "line"]
                if alarm_notification.email_notify and alarm_notification.line_notify
                else ["email"]
                if alarm_notification.email_notify
                else ["line"]
                if alarm_notification.line_notify
                else None,
            )
            if alarm_notification
            else NotificationEntity(),
        )
