from datetime import datetime
from typing import Literal, overload, override

import jieba  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql.ext import to_tsvector

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Node as DeviceModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository
from src.modules.shared.domain.value_objects import TimestampMetaData

from ....domain.entities import Device as DeviceEntity
from ....domain.entities import InstantCache as InstantCacheEntity
from ....domain.repositories import InstantCacheRepository
from ....domain.value_objects import WorkOrderStatus, WorkOrderType
from ...models import MaintenanceRule as MaintenanceRuleModel
from ...models import WorkOrderInstantCache as WorkOrderInstantCacheModel


class SqlAlchemyWorkOrderInstantCacheRepository(
    InstantCacheRepository,
    SqlAlchemyGenericRepository[InstantCacheEntity, WorkOrderInstantCacheModel],
):
    orm_model: type[WorkOrderInstantCacheModel] = WorkOrderInstantCacheModel

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[InstantCacheEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[InstantCacheEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[InstantCacheEntity] | tuple[int, list[InstantCacheEntity]]:
        stmt = select(WorkOrderInstantCacheModel).where(
            WorkOrderInstantCacheModel.device.has(DeviceModel.plant_id == plant_id.hex)
        )

        if work_order_type is not None:
            stmt = stmt.where(
                WorkOrderInstantCacheModel.maintenance_rule.has(
                    MaintenanceRuleModel.work_order_type == work_order_type
                )
            )

        if status is not None:
            for cache_status in status:
                match cache_status:
                    case WorkOrderStatus.scheduled:
                        stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at > datetime.now())
                    case WorkOrderStatus.pending:
                        stmt = stmt.where(
                            WorkOrderInstantCacheModel.dispatched_at <= datetime.now()
                        )
                    case _:
                        if page is not None and size is not None:
                            return 0, []
                        else:
                            return []

        if date_filter_type is not None:
            if start_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at >= start_datetime)
            if end_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderInstantCacheModel.search_vector.op("@@")(
                    func.plainto_tsquery("simple", search)
                )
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
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[InstantCacheEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[InstantCacheEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[InstantCacheEntity] | tuple[int, list[InstantCacheEntity]]:
        stmt = (
            select(WorkOrderInstantCacheModel)
            .join(WorkOrderInstantCacheModel.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id.hex),
                RoleModel.active.is_(True),
            )
        )

        if work_order_type is not None:
            stmt = stmt.where(
                WorkOrderInstantCacheModel.maintenance_rule.has(
                    MaintenanceRuleModel.work_order_type == work_order_type
                )
            )

        if status is not None:
            for cache_status in status:
                match cache_status:
                    case WorkOrderStatus.scheduled:
                        stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at > datetime.now())
                    case WorkOrderStatus.pending:
                        stmt = stmt.where(
                            WorkOrderInstantCacheModel.dispatched_at <= datetime.now()
                        )
                    case _:
                        if page is not None and size is not None:
                            return 0, []
                        else:
                            return []

        if date_filter_type is not None:
            if start_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at >= start_datetime)
            if end_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCacheModel.dispatched_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderInstantCacheModel.search_vector.op("@@")(
                    func.plainto_tsquery("simple", search)
                )
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_maintenance_rule_recurrence_at(
        self,
        maintenance_rule_id: GenericUUID,
        recurrence_at: datetime,
        skip_filter: bool = False,
    ) -> InstantCacheEntity | None:
        stmt = (
            select(WorkOrderInstantCacheModel)
            .where(
                WorkOrderInstantCacheModel.maintenance_rule_id == maintenance_rule_id,
                WorkOrderInstantCacheModel.recurrence_at == recurrence_at,
            )
            .execution_options(skip_filter=skip_filter)
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: InstantCacheEntity) -> WorkOrderInstantCacheModel:
        stmt = select(UserModel).where(UserModel.id == entity.created_by_id)
        user = self._session.scalar(stmt)

        content_to_cut = f"{entity.device.name or ''} {entity.info or ''} {entity.remark or ''} {user.name if user else ''}"
        segmented_content = " ".join(jieba.cut(content_to_cut))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        return WorkOrderInstantCacheModel(
            **entity.to_dict(exclude={"device", "created_by_id", "timestamp"}),
            search_vector=to_tsvector(
                "simple", f"{segmented_content} {entity.id} {entity.maintenance_rule_id}"
            ),
            device_id=entity.device.id,
        )

    @override
    async def _model_to_entity(self, model: WorkOrderInstantCacheModel) -> InstantCacheEntity:
        return InstantCacheEntity(
            id=GenericUUID(model.id.hex),
            recurrence_at=model.recurrence_at,
            device=DeviceEntity(id=GenericUUID(model.device_id.hex)),
            dispatched_at=model.dispatched_at,
            info=model.info,
            remark=model.remark,
            maintenance_rule_id=GenericUUID(model.maintenance_rule_id.hex),
            created_by_id=GenericUUID(model.maintenance_rule.created_by_id.hex)
            if model.maintenance_rule.created_by_id
            else None,
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
            reminder_version=model.reminder_version,
            is_deleted=model.deleted_at is not None,
        )
