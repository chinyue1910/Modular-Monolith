from collections import defaultdict
from datetime import datetime, timedelta
from typing import Literal, cast, overload, override

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Device as DeviceModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import SensorTag as SensorTagModel
from src.modules.iot_infra.infrastructure.models import TimeSeries as TimeSeriesModel
from src.modules.shared.application.providers import EmbedProvider
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import AlertRule as AlertRuleEntity
from ....domain.entities import Condition as ConditionEntity
from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.repositories import AlertRuleRepository
from ....domain.value_objects import (
    DeviationCriteria,
    EvaluationType,
    NotificationPolicy,
    ThresholdCriteria,
)
from ...models.sqlalchemy import AlertRule as AlertRuleModel
from ...models.sqlalchemy import Condition as ConditionModel


class SqlAlchemyAlertRuleRepository(
    AlertRuleRepository, SqlAlchemyGenericRepository[AlertRuleEntity, AlertRuleModel]
):
    orm_model: type[AlertRuleModel] = AlertRuleModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[AlertRuleModel]]:
        return select(AlertRuleModel).options(
            selectinload(AlertRuleModel.conditions)
            .load_only(
                ConditionModel.id,
                ConditionModel.sensor_tag_id,
                ConditionModel.evaluation_type,
                ConditionModel.operator,
                ConditionModel.value,
                ConditionModel.percentage,
                ConditionModel.offset,
            )
            .joinedload(ConditionModel.sensor_tag)
            .load_only(
                SensorTagModel.id,
                SensorTagModel.name,
                SensorTagModel.device_id,
                SensorTagModel.data_type,
                SensorTagModel.topic,
            )
            .joinedload(SensorTagModel.device)
            .load_only(DeviceModel.id, DeviceModel.name),
            joinedload(AlertRuleModel.plant).load_only(PlantModel.id),
        )

    def __init__(self, session: Session, embed_provider: EmbedProvider):
        super().__init__(session)
        self.embed_provider: EmbedProvider = embed_provider

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRuleEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRuleEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRuleEntity] | tuple[int, list[AlertRuleEntity]]:
        stmt = self._default_stmt.where(AlertRuleModel.plant_id == plant_id)

        if device_types is not None:
            stmt = stmt.where(
                AlertRuleModel.conditions.any(
                    ConditionModel.sensor_tag.has(DeviceModel.device_type.in_(device_types))
                )
            )

        if search is not None:
            stmt = stmt.where(
                AlertRuleModel.search_vector.cosine_distance(self.embed_provider.embed(search))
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
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRuleEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRuleEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRuleEntity] | tuple[int, list[AlertRuleEntity]]:
        stmt = (
            self._default_stmt.join(AlertRuleModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if device_types is not None:
            stmt = stmt.where(
                AlertRuleModel.conditions.any(
                    ConditionModel.sensor_tag.has(DeviceModel.device_type.in_(device_types))
                )
            )

        if search is not None:
            stmt = stmt.where(
                AlertRuleModel.search_vector.cosine_distance(self.embed_provider.embed(search))
                < 0.3
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_sensor_tag_latest_values(
        self, sensor_tag_ids: list[GenericUUID]
    ) -> dict[GenericUUID, list[float | None]]:
        stmt = (
            select(TimeSeriesModel)
            .where(
                TimeSeriesModel.sensor_tag_id.in_(sensor_tag_ids),
                TimeSeriesModel.timestamp > datetime.now() - timedelta(hours=1),
            )
            .order_by(TimeSeriesModel.timestamp.asc())
        )
        instances = self._session.scalars(stmt)

        result: dict[GenericUUID, list[float | None]] = defaultdict(list)
        for instance in instances:
            result[GenericUUID(instance.sensor_tag_id.hex)].append(instance.value)
        return result

    @override
    async def _entity_to_model(self, entity: AlertRuleEntity) -> AlertRuleModel:
        embedding = self.embed_provider.embed(
            f"{entity.id} {entity.name} {entity.alert_severity} {entity.code} {entity.message} {entity.description}"
        )

        if (instance := self._session.get(AlertRuleModel, entity.id)) is None:
            instance = AlertRuleModel(
                id=entity.id,
                name=entity.name,
                code=entity.code,
                message=entity.message,
                alert_severity=entity.alert_severity,
                active=entity.active,
                auto_create_work_order=entity.auto_create_work_order,
                condition_strategy=entity.condition_strategy,
                plant_id=entity.plant_id,
                required_consecutive_occurrences=entity.notification_policy.required_consecutive_occurrences,
                delay_between_notifications=entity.notification_policy.delay_between_notifications,
                search_vector=embedding,
                conditions=[
                    ConditionModel(
                        id=condition.id,
                        sensor_tag_id=condition.sensor_tag.id,
                        evaluation_type=condition.criteria_categorization.evaluation_type,
                        operator=condition.criteria_categorization.operator,
                        value=condition.criteria_categorization.value,
                        percentage=condition.criteria_categorization.percentage
                        if isinstance(condition.criteria_categorization, ThresholdCriteria)
                        else None,
                        offset=condition.criteria_categorization.offset
                        if isinstance(condition.criteria_categorization, DeviationCriteria)
                        else None,
                    )
                    for condition in entity.conditions
                ],
            )
        else:
            instance.name = entity.name
            instance.code = entity.code
            instance.message = entity.message
            instance.alert_severity = entity.alert_severity
            instance.active = entity.active
            instance.auto_create_work_order = entity.auto_create_work_order
            instance.condition_strategy = entity.condition_strategy
            instance.plant_id = entity.plant_id
            instance.required_consecutive_occurrences = (
                entity.notification_policy.required_consecutive_occurrences
            )
            instance.delay_between_notifications = (
                entity.notification_policy.delay_between_notifications
            )
            instance.search_vector = embedding
            instance.conditions = [
                ConditionModel(
                    id=condition.id,
                    sensor_tag_id=condition.sensor_tag.id,
                    evaluation_type=condition.criteria_categorization.evaluation_type,
                    operator=condition.criteria_categorization.operator,
                    value=condition.criteria_categorization.value,
                    percentage=condition.criteria_categorization.percentage
                    if isinstance(condition.criteria_categorization, ThresholdCriteria)
                    else None,
                    offset=condition.criteria_categorization.offset
                    if isinstance(condition.criteria_categorization, DeviationCriteria)
                    else None,
                )
                for condition in entity.conditions
            ]
        return instance

    @override
    async def _model_to_entity(self, model: AlertRuleModel) -> AlertRuleEntity:
        return AlertRuleEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            code=model.code,
            message=model.message,
            alert_severity=model.alert_severity,
            active=model.active,
            auto_create_work_order=model.auto_create_work_order,
            condition_strategy=model.condition_strategy,
            plant_id=GenericUUID(model.plant_id.hex),
            notification_policy=NotificationPolicy(
                required_consecutive_occurrences=model.required_consecutive_occurrences,
                delay_between_notifications=model.delay_between_notifications,
            ),
            conditions=[
                ConditionEntity(
                    id=GenericUUID(condition.id.hex),
                    sensor_tag=SensorTagEntity(
                        id=GenericUUID(condition.sensor_tag_id.hex),
                        name=condition.sensor_tag.name,
                        device_id=GenericUUID(condition.sensor_tag.device_id.hex)
                        if condition.sensor_tag.device_id
                        else None,
                        device_name=condition.sensor_tag.device.name
                        if condition.sensor_tag.device
                        else None,
                        data_type=condition.sensor_tag.data_type,
                        topic=condition.sensor_tag.topic,
                    ),
                    criteria_categorization=ThresholdCriteria(
                        evaluation_type=condition.evaluation_type,
                        operator=cast(Literal["gt", "ge", "eq", "le", "lt"], condition.operator),
                        value=condition.value,
                        percentage=condition.percentage,
                    )
                    if condition.evaluation_type == EvaluationType.threshold
                    else DeviationCriteria(
                        evaluation_type=condition.evaluation_type,
                        operator=cast(Literal["gt", "ge", "eq", "le", "lt"], condition.operator),
                        value=condition.value,
                        offset=cast(int, condition.offset),
                    ),
                )
                for condition in model.conditions
            ],
        )
