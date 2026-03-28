from datetime import datetime
from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Device as DeviceModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import SensorTag as SensorTagModel
from src.modules.work_order.infrastructure.models import WorkOrder as WorkOrderModel
from src.modules.shared.application.providers import EmbedProvider
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import AlertRecord as AlertRecordEntity
from ....domain.entities import ObservedValue as ObservedValueEntity
from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.entities import WorkOrder as WorkOrderEntity
from ....domain.repositories import AlertRecordRepository
from ....domain.value_objects import Acknowledgment, AlertSeverity
from ...models.sqlalchemy import AlertRecord as AlertRecordModel
from ...models.sqlalchemy import AlertRule as AlertRuleModel
from ...models.sqlalchemy import Condition as ConditionModel
from ...models.sqlalchemy import ObservedValue as ObservedValueModel


class SqlAlchemyAlertRecordRepository(
    AlertRecordRepository, SqlAlchemyGenericRepository[AlertRecordEntity, AlertRecordModel]
):
    orm_model: type[AlertRecordModel] = AlertRecordModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[AlertRecordModel]]:
        return select(AlertRecordModel).options(
            joinedload(AlertRecordModel.acknowledged_by).load_only(UserModel.id, UserModel.name),
            selectinload(AlertRecordModel.observed_values)
            .load_only(
                ObservedValueModel.id,
                ObservedValueModel.value,
                ObservedValueModel.trigger,
                ObservedValueModel.sensor_tag_id,
            )
            .joinedload(ObservedValueModel.sensor_tag)
            .load_only(
                SensorTagModel.id,
                SensorTagModel.name,
                SensorTagModel.device_id,
                SensorTagModel.data_type,
                SensorTagModel.topic,
            )
            .joinedload(SensorTagModel.device)
            .load_only(DeviceModel.id, DeviceModel.name),
            selectinload(AlertRecordModel.work_orders).load_only(
                WorkOrderModel.id, WorkOrderModel.status
            ),
        )

    def __init__(self, session: Session, embed_provider: EmbedProvider):
        super().__init__(session)
        self.embed_provider: EmbedProvider = embed_provider

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRecordEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRecordEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRecordEntity] | tuple[int, list[AlertRecordEntity]]:
        stmt = self._default_stmt.where(
            AlertRecordModel.alert_rule.has(AlertRuleModel.plant_id == plant_id)
        )

        if alert_severity is not None:
            stmt = stmt.where(AlertRecordModel.alert_severity == alert_severity)

        if device_ids is not None:
            stmt = stmt.join(AlertRecordModel.alert_rule).where(
                AlertRuleModel.conditions.any(
                    ConditionModel.sensor_tag.has(SensorTagModel.device_id.in_(device_ids))
                )
            )

        if acked_status is not None:
            stmt = stmt.where(
                AlertRecordModel.acknowledged_at.isnot(None)
                if acked_status
                else AlertRecordModel.acknowledged_at.is_(None)
            )

        if start_at is not None:
            stmt = stmt.where(AlertRecordModel.timestamp >= start_at)

        if end_at is not None:
            stmt = stmt.where(AlertRecordModel.timestamp <= end_at)

        if search is not None:
            stmt = stmt.where(
                AlertRecordModel.search_vector.cosine_distance(self.embed_provider.embed(search))
                < 0.3
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRecordEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRecordEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRecordEntity] | tuple[int, list[AlertRecordEntity]]:
        stmt = (
            self._default_stmt.join(AlertRecordModel.alert_rule)
            .join(AlertRuleModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if alert_severity is not None:
            stmt = stmt.where(AlertRecordModel.alert_severity == alert_severity)

        if device_ids is not None:
            stmt = stmt.join(AlertRecordModel.alert_rule).where(
                AlertRuleModel.conditions.any(
                    ConditionModel.sensor_tag.has(SensorTagModel.device_id.in_(device_ids))
                )
            )

        if acked_status is not None:
            stmt = stmt.where(
                AlertRecordModel.acknowledged_at.isnot(None)
                if acked_status
                else AlertRecordModel.acknowledged_at.is_(None)
            )

        if start_at is not None:
            stmt = stmt.where(AlertRecordModel.timestamp >= start_at)

        if end_at is not None:
            stmt = stmt.where(AlertRecordModel.timestamp <= end_at)

        if search is not None:
            stmt = stmt.where(
                AlertRecordModel.search_vector.cosine_distance(self.embed_provider.embed(search))
                < 0.3
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: AlertRecordEntity) -> AlertRecordModel:
        embedding = self.embed_provider.embed(
            f"{entity.id} {entity.timestamp.strftime('%Y-%m-%d %H:%M:%S')} {entity.alert_severity} {entity.code} {entity.message}"
        )

        if (instance := self._session.get(AlertRecordModel, entity.id)) is None:
            instance = AlertRecordModel(
                id=entity.id,
                timestamp=entity.timestamp,
                code=entity.code,
                message=entity.message,
                alert_severity=entity.alert_severity,
                acknowledged_at=entity.ack.acknowledged_at if entity.ack else None,
                acknowledged_message=entity.ack.message if entity.ack else None,
                search_vector=embedding,
                alert_rule_id=entity.alert_rule_id,
                acknowledged_by_id=entity.ack.acknowledged_by_id if entity.ack else None,
                observed_values=[
                    ObservedValueModel(
                        id=observed_value.id,
                        sensor_tag_id=observed_value.sensor_tag.id,
                        value=observed_value.value,
                        trigger=observed_value.trigger,
                    )
                    for observed_value in entity.observed_values
                ],
            )
        else:
            instance.timestamp = entity.timestamp
            instance.code = entity.code
            instance.message = entity.message
            instance.alert_severity = entity.alert_severity
            instance.acknowledged_at = entity.ack.acknowledged_at if entity.ack else None
            instance.acknowledged_message = entity.ack.message if entity.ack else None
            instance.search_vector = embedding
            instance.alert_rule_id = entity.alert_rule_id
            instance.acknowledged_by_id = entity.ack.acknowledged_by_id if entity.ack else None
            instance.observed_values = [
                ObservedValueModel(
                    id=observed_value.id,
                    sensor_tag_id=observed_value.sensor_tag.id,
                    value=observed_value.value,
                    trigger=observed_value.trigger,
                )
                for observed_value in entity.observed_values
            ]
        return instance

    @override
    async def _model_to_entity(self, model: AlertRecordModel) -> AlertRecordEntity:
        return AlertRecordEntity(
            id=GenericUUID(model.id.hex),
            alert_rule_id=GenericUUID(model.alert_rule_id.hex),
            timestamp=model.timestamp,
            code=model.code,
            message=model.message,
            alert_severity=AlertSeverity(model.alert_severity),
            ack=Acknowledgment(
                acknowledged_at=model.acknowledged_at,
                acknowledged_by_id=GenericUUID(model.acknowledged_by_id.hex),
                acknowledged_by_name=model.acknowledged_by.name if model.acknowledged_by else None,
                message=model.acknowledged_message if model.acknowledged_message else None,
            )
            if model.acknowledged_at and model.acknowledged_by_id
            else None,
            observed_values=[
                ObservedValueEntity(
                    sensor_tag=SensorTagEntity(
                        id=GenericUUID(observed_value.sensor_tag_id.hex),
                        name=observed_value.sensor_tag.name,
                        device_id=GenericUUID(observed_value.sensor_tag.device_id.hex)
                        if observed_value.sensor_tag.device_id
                        else None,
                        device_name=observed_value.sensor_tag.device.name
                        if observed_value.sensor_tag.device
                        else None,
                        data_type=observed_value.sensor_tag.data_type,
                        topic=observed_value.sensor_tag.topic,
                    ),
                    value=observed_value.value,
                    trigger=observed_value.trigger,
                )
                for observed_value in model.observed_values
                if observed_value.sensor_tag_id
            ],
            work_orders=[
                WorkOrderEntity(id=GenericUUID(work_order.id.hex), status=work_order.status)
                for work_order in model.work_orders
            ],
        )
