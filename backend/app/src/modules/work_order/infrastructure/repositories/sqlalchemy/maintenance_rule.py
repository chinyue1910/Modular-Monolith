from datetime import date, datetime
from typing import Literal, overload, override
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Device as DeviceModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.modules.shared.application.providers import EmbedProvider
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import AuditLog as AuditLogEntity
from ....domain.entities import Device as DeviceEntity
from ....domain.entities import MaintenanceRule as MaintenanceRuleEntity
from ....domain.entities import MaintenanceRuleException as MaintenanceRuleExceptionEntity
from ....domain.repositories import MaintenanceRuleRepository
from ....domain.value_objects import (
    EndRuleType,
    IntervalDaysRule,
    MaintenanceRuleInfo,
    MaintenanceRuleStatus,
    RecurrenceType,
    ReviewLifeCycle,
    RunningHoursRule,
    TimesEndRule,
    UntilEndRule,
    WorkOrderInfo,
    WorkOrderStatus,
    WorkOrderType,
)
from ...models import MaintenanceRule as MaintenanceRuleModel
from ...models import MaintenanceRuleException as MaintenanceRuleExceptionModel
from ...models import WorkOrder as WorkOrderModel


class SqlAlchemyMaintenanceRuleRepository(
    MaintenanceRuleRepository,
    SqlAlchemyGenericRepository[MaintenanceRuleEntity, MaintenanceRuleModel],
):
    orm_model: type[MaintenanceRuleModel] = MaintenanceRuleModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[MaintenanceRuleModel]]:
        return select(MaintenanceRuleModel).options(
            joinedload(MaintenanceRuleModel.device).load_only(DeviceModel.id, DeviceModel.name),
            selectinload(MaintenanceRuleModel.maintenance_rule_exceptions)
            .load_only(
                MaintenanceRuleExceptionModel.id,
                MaintenanceRuleExceptionModel.recurrence_at,
                MaintenanceRuleExceptionModel.info,
                MaintenanceRuleExceptionModel.remark,
                MaintenanceRuleExceptionModel.device_id,
                MaintenanceRuleExceptionModel.dispatched_at,
                MaintenanceRuleExceptionModel.is_cancelled,
            )
            .joinedload(MaintenanceRuleExceptionModel.device)
            .load_only(DeviceModel.id, DeviceModel.name),
        )

    def __init__(self, session: Session, embed_provider: EmbedProvider):
        super().__init__(session)
        self.embed_provider: EmbedProvider = embed_provider

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintenanceRuleEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintenanceRuleEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintenanceRuleEntity] | tuple[int, list[MaintenanceRuleEntity]]:
        stmt = self._default_stmt.where(
            MaintenanceRuleModel.device.has(DeviceModel.plant_id == plant_id),
        )

        if status is not None:
            stmt = stmt.where(MaintenanceRuleModel.status == status)

        if device_ids is not None:
            stmt = stmt.where(MaintenanceRuleModel.device_id.in_(device_ids))

        if created_by_ids is not None:
            stmt = stmt.where(MaintenanceRuleModel.created_by_id.in_(created_by_ids))

        if date_filter_type is not None:
            match date_filter_type:
                case "created_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.created_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.created_at <= end_at)
                case "reviewed_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.reviewed_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.reviewed_at <= end_at)
                case "cancelled_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.cancelled_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.cancelled_at <= end_at)

        if review_filter_type is not None:
            match review_filter_type:
                case "overdue":
                    stmt = stmt.where(MaintenanceRuleModel.start_at < date.today())
                case "normal":
                    stmt = stmt.where(MaintenanceRuleModel.start_at >= date.today())

        if recurrence_type is not None:
            match recurrence_type:
                case "single":
                    stmt = stmt.where(MaintenanceRuleModel.recurrence_type.is_(None))
                case "recurring":
                    stmt = stmt.where(MaintenanceRuleModel.recurrence_type.isnot(None))

        if remain_status is not None:
            match remain_status:
                case "ongoing":
                    stmt = stmt.where(
                        MaintenanceRuleModel.work_orders.any(
                            WorkOrderModel.status != WorkOrderStatus.cancelled
                        )
                    )
                case "terminated":
                    stmt = stmt.where(
                        ~MaintenanceRuleModel.work_orders.any(
                            WorkOrderModel.status != WorkOrderStatus.cancelled
                        )
                    )

        if cancelled_work_orders is not None and cancelled_work_orders_operator is not None:
            subquery = (
                select(func.count(WorkOrderModel.id))
                .where(
                    WorkOrderModel.maintenance_rule_id == MaintenanceRuleModel.id,
                    WorkOrderModel.status == WorkOrderStatus.cancelled,
                )
                .scalar_subquery()
            )
            match cancelled_work_orders_operator:
                case "gt":
                    stmt = stmt.having(subquery > cancelled_work_orders)
                case "ge":
                    stmt = stmt.having(subquery >= cancelled_work_orders)
                case "eq":
                    stmt = stmt.having(subquery == cancelled_work_orders)
                case "le":
                    stmt = stmt.having(subquery <= cancelled_work_orders)
                case "lt":
                    stmt = stmt.having(subquery < cancelled_work_orders)

        if search is not None:
            stmt = stmt.where(
                MaintenanceRuleModel.search_vector.cosine_distance(
                    self.embed_provider.embed(search)
                )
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
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintenanceRuleEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintenanceRuleEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        review_filter_type: Literal["overdue", "normal"] | None = None,
        recurrence_type: Literal["single", "recurring"] | None = None,
        remain_status: Literal["ongoing", "terminated"] | None = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintenanceRuleEntity] | tuple[int, list[MaintenanceRuleEntity]]:
        stmt = (
            self._default_stmt.join(MaintenanceRuleModel.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if status is not None:
            stmt = stmt.where(MaintenanceRuleModel.status == status)

        if device_ids is not None:
            stmt = stmt.where(MaintenanceRuleModel.device_id.in_(device_ids))

        if created_by_ids is not None:
            stmt = stmt.where(MaintenanceRuleModel.created_by_id.in_(created_by_ids))

        if date_filter_type is not None:
            match date_filter_type:
                case "created_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.created_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.created_at <= end_at)
                case "reviewed_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.reviewed_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.reviewed_at <= end_at)
                case "cancelled_at":
                    if start_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.cancelled_at >= start_at)
                    if end_at is not None:
                        stmt = stmt.where(MaintenanceRuleModel.cancelled_at <= end_at)

        if review_filter_type is not None:
            match review_filter_type:
                case "overdue":
                    stmt = stmt.where(MaintenanceRuleModel.start_at < date.today())
                case "normal":
                    stmt = stmt.where(MaintenanceRuleModel.start_at >= date.today())

        if recurrence_type is not None:
            match recurrence_type:
                case "single":
                    stmt = stmt.where(MaintenanceRuleModel.recurrence_type.is_(None))
                case "recurring":
                    stmt = stmt.where(MaintenanceRuleModel.recurrence_type.isnot(None))

        if remain_status is not None:
            match remain_status:
                case "ongoing":
                    stmt = stmt.where(
                        MaintenanceRuleModel.work_orders.any(
                            WorkOrderModel.status != WorkOrderStatus.cancelled
                        )
                    )
                case "terminated":
                    stmt = stmt.where(
                        ~MaintenanceRuleModel.work_orders.any(
                            WorkOrderModel.status != WorkOrderStatus.cancelled
                        )
                    )

        if cancelled_work_orders is not None and cancelled_work_orders_operator is not None:
            subquery = (
                select(func.count(WorkOrderModel.id))
                .where(
                    WorkOrderModel.maintenance_rule_id == MaintenanceRuleModel.id,
                    WorkOrderModel.status == WorkOrderStatus.cancelled,
                )
                .scalar_subquery()
            )
            match cancelled_work_orders_operator:
                case "gt":
                    stmt = stmt.having(subquery > cancelled_work_orders)
                case "ge":
                    stmt = stmt.having(subquery >= cancelled_work_orders)
                case "eq":
                    stmt = stmt.having(subquery == cancelled_work_orders)
                case "le":
                    stmt = stmt.having(subquery <= cancelled_work_orders)
                case "lt":
                    stmt = stmt.having(subquery < cancelled_work_orders)

        if search is not None:
            stmt = stmt.where(
                MaintenanceRuleModel.search_vector.cosine_distance(
                    self.embed_provider.embed(search)
                )
                < 0.3
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_active_rules(
        self, recurrence_type: RecurrenceType | None = None
    ) -> list[MaintenanceRuleEntity]:
        stmt = self._default_stmt.where(
            MaintenanceRuleModel.status == MaintenanceRuleStatus.approved,
            MaintenanceRuleModel.start_at <= date.today(),
            or_(
                and_(
                    MaintenanceRuleModel.end_rule_type == EndRuleType.until,
                    MaintenanceRuleModel.end_rule_value >= datetime.now().timestamp(),
                ),
                and_(
                    MaintenanceRuleModel.end_rule_type == EndRuleType.times,
                    select(func.count(WorkOrderModel.id))
                    .where(
                        WorkOrderModel.maintenance_rule_id == MaintenanceRuleModel.id,
                        WorkOrderModel.status != WorkOrderStatus.cancelled,
                    )
                    .scalar_subquery()
                    < MaintenanceRuleModel.end_rule_value,
                ),
                MaintenanceRuleModel.end_rule_type.is_(None),
            ),
        )

        match recurrence_type:
            case RecurrenceType.running_hours:
                stmt = stmt.where(
                    MaintenanceRuleModel.recurrence_type == RecurrenceType.running_hours,
                )
            case RecurrenceType.interval_days:
                stmt = stmt.where(
                    MaintenanceRuleModel.recurrence_type == RecurrenceType.interval_days,
                )
            case _:
                stmt = stmt.where(
                    MaintenanceRuleModel.recurrence_type.is_(None),
                )

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_plant_virtual_work_order_in_range(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        start_at: datetime | None = None,
    ) -> list[MaintenanceRuleEntity]:
        stmt = self._default_stmt.where(
            MaintenanceRuleModel.device.has(DeviceModel.plant_id == plant_id),
            MaintenanceRuleModel.status == MaintenanceRuleStatus.approved,
        )

        if work_order_type is not None:
            stmt = stmt.where(MaintenanceRuleModel.work_order_type == work_order_type)

        if start_at is not None:
            stmt = stmt.where(MaintenanceRuleModel.start_at <= start_at)

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_user_virtual_work_order_in_range(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        start_at: datetime | None = None,
    ) -> list[MaintenanceRuleEntity]:
        stmt = (
            self._default_stmt.join(MaintenanceRuleModel.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
                MaintenanceRuleModel.status == MaintenanceRuleStatus.approved,
            )
        )

        if work_order_type is not None:
            stmt = stmt.where(MaintenanceRuleModel.work_order_type == work_order_type)

        if start_at is not None:
            stmt = stmt.where(MaintenanceRuleModel.start_at <= start_at)

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: MaintenanceRuleEntity) -> MaintenanceRuleModel:
        embedding = self.embed_provider.embed(
            f"{entity.id} {entity.info.title} {entity.info.info} {entity.info.remark}"
        )

        if (
            instance := self._session.get(
                MaintenanceRuleModel, entity.id, execution_options={"skip_filter": False}
            )
        ) is None:
            instance = MaintenanceRuleModel(
                id=entity.id,
                work_order_type=entity.work_order_type,
                status=entity.status,
                title=entity.info.title,
                info=entity.info.info,
                remark=entity.info.remark,
                start_at=entity.start_at,
                dispatched_at=entity.dispatched_at,
                approved_at=entity.review_life_cycle.approved_at,
                rejected_at=entity.review_life_cycle.rejected_at,
                rejected_message=entity.review_life_cycle.rejected_message,
                cancelled_at=entity.review_life_cycle.cancelled_at,
                cancelled_message=entity.review_life_cycle.cancelled_message,
                recurrence_type=entity.recurrence_rule.type if entity.recurrence_rule else None,
                recurrence_period=entity.recurrence_rule.period
                if isinstance(entity.recurrence_rule, IntervalDaysRule)
                else None,
                recurrence_unit=entity.recurrence_rule.unit
                if isinstance(entity.recurrence_rule, IntervalDaysRule)
                else None,
                end_rule_type=entity.end_rule.type if entity.end_rule else None,
                end_rule_value=entity.end_rule.times
                if isinstance(entity.end_rule, TimesEndRule)
                else int(datetime.combine(entity.end_rule.end_at, datetime.min.time()).timestamp())
                if isinstance(entity.end_rule, UntilEndRule)
                else None,
                search_vector=embedding,
                device_id=entity.device.id,
                maintenance_rule_exceptions=[
                    MaintenanceRuleExceptionModel(
                        id=exception.id,
                        recurrence_at=exception.recurrence_at,
                        info=exception.info.info,
                        remark=exception.info.remark,
                        dispatched_at=exception.dispatched_at,
                        is_cancelled=exception.is_cancelled,
                        device_id=exception.device.id,
                    )
                    for exception in entity.maintenance_rule_exceptions
                ],
                deleted_at=datetime.now() if entity.is_deleted else None,
            )
        else:
            instance.work_order_type = entity.work_order_type
            instance.status = entity.status
            instance.title = entity.info.title
            instance.info = entity.info.info
            instance.remark = entity.info.remark
            instance.start_at = entity.start_at
            instance.dispatched_at = entity.dispatched_at
            instance.approved_at = entity.review_life_cycle.approved_at
            instance.rejected_at = entity.review_life_cycle.rejected_at
            instance.rejected_message = entity.review_life_cycle.rejected_message
            instance.cancelled_at = entity.review_life_cycle.cancelled_at
            instance.cancelled_message = entity.review_life_cycle.cancelled_message
            instance.recurrence_type = (
                entity.recurrence_rule.type if entity.recurrence_rule else None
            )
            instance.recurrence_period = (
                entity.recurrence_rule.period
                if isinstance(entity.recurrence_rule, IntervalDaysRule)
                else None
            )
            instance.recurrence_unit = (
                entity.recurrence_rule.unit
                if isinstance(entity.recurrence_rule, IntervalDaysRule)
                else None
            )
            instance.end_rule_type = entity.end_rule.type if entity.end_rule else None
            instance.end_rule_value = (
                entity.end_rule.times
                if isinstance(entity.end_rule, TimesEndRule)
                else int(datetime.combine(entity.end_rule.end_at, datetime.min.time()).timestamp())
                if isinstance(entity.end_rule, UntilEndRule)
                else None
            )
            instance.search_vector = embedding
            instance.device_id = entity.device.id
            instance.maintenance_rule_exceptions = [
                MaintenanceRuleExceptionModel(
                    id=exception.id,
                    recurrence_at=exception.recurrence_at,
                    info=exception.info.info,
                    remark=exception.info.remark,
                    dispatched_at=exception.dispatched_at,
                    is_cancelled=exception.is_cancelled,
                    device_id=exception.device.id,
                )
                for exception in entity.maintenance_rule_exceptions
            ]
            instance.deleted_at = datetime.now() if entity.is_deleted else None
        return instance

    @override
    async def _model_to_entity(self, model: MaintenanceRuleModel) -> MaintenanceRuleEntity:
        audit_logs = await self.get_event_history(GenericUUID(model.id.hex))
        created_by_ids = [getattr(log, "created_by_id", None) for log in audit_logs]
        stmt = select(UserModel).where(UserModel.id.in_(created_by_ids))
        users = self._session.scalars(stmt).all()
        user_map: dict[UUID, str] = {user.id: user.name for user in users}

        return MaintenanceRuleEntity(
            _version=len(audit_logs),
            id=GenericUUID(model.id.hex),
            work_order_type=model.work_order_type,
            device=DeviceEntity(id=GenericUUID(model.device_id.hex), name=model.device.name),
            status=model.status,
            info=MaintenanceRuleInfo(title=model.title, info=model.info, remark=model.remark),
            start_at=model.start_at,
            dispatched_at=model.dispatched_at,
            review_life_cycle=ReviewLifeCycle(
                approved_at=model.approved_at,
                rejected_at=model.rejected_at,
                rejected_message=model.rejected_message,
                cancelled_at=model.cancelled_at,
                cancelled_message=model.cancelled_message,
            ),
            recurrence_rule=IntervalDaysRule(
                period=model.recurrence_period,
                unit=model.recurrence_unit,
            )
            if model.recurrence_type == RecurrenceType.interval_days
            and model.recurrence_unit
            and model.recurrence_period
            else RunningHoursRule(
                hours=model.recurrence_period,
            )
            if model.recurrence_type == RecurrenceType.running_hours and model.recurrence_period
            else None,
            end_rule=TimesEndRule(times=model.end_rule_value)
            if model.end_rule_type == EndRuleType.times and model.end_rule_value
            else UntilEndRule(end_at=datetime.fromtimestamp(model.end_rule_value).date())
            if model.end_rule_type == EndRuleType.until and model.end_rule_value
            else None,
            is_deleted=model.deleted_at is not None,
            maintenance_rule_exceptions=[
                MaintenanceRuleExceptionEntity(
                    id=GenericUUID(exception.id.hex),
                    recurrence_at=exception.recurrence_at,
                    info=WorkOrderInfo(info=exception.info, remark=exception.remark),
                    device=DeviceEntity(
                        id=GenericUUID(exception.device_id.hex), name=exception.device.name
                    ),
                    dispatched_at=exception.dispatched_at,
                    is_cancelled=exception.is_cancelled,
                )
                for exception in model.maintenance_rule_exceptions
            ],
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
            audit_logs=[
                AuditLogEntity(
                    id=audit_log.id,
                    event_type=audit_log.event_type,
                    occurred_on=audit_log.occurred_on,
                    trigger_by_id=audit_log.created_by_id,
                    trigger_name=user_map.get(audit_log.created_by_id, None)
                    if audit_log.created_by_id is not None
                    else None,
                    message=getattr(audit_log, "message", None),
                )
                for audit_log in audit_logs
            ],
        )
