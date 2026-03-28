from datetime import datetime
from typing import Literal, overload, override
from uuid import UUID

from sqlalchemy import select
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
from ....domain.entities import WorkOrder as WorkOrderEntity
from ....domain.repositories import WorkOrderRepository
from ....domain.value_objects import ProcessLifeCycle, WorkOrderInfo, WorkOrderStatus, WorkOrderType
from ...models import MaintenanceRule as MaintenanceRuleModel
from ...models import WorkOrder as WorkOrderModel
from ...models import WorkOrderPicture as WorkOrderPictureModel


class SqlAlchemyWorkOrderRepository(
    WorkOrderRepository, SqlAlchemyGenericRepository[WorkOrderEntity, WorkOrderModel]
):
    orm_model: type[WorkOrderModel] = WorkOrderModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[WorkOrderModel]]:
        return select(WorkOrderModel).options(
            joinedload(WorkOrderModel.device).load_only(DeviceModel.id, DeviceModel.name),
            selectinload(WorkOrderModel.pictures).load_only(WorkOrderPictureModel.id),
        )

    def __init__(self, session: Session, embed_provider: EmbedProvider):
        super().__init__(session)
        self.embed_provider: EmbedProvider = embed_provider

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderEntity] | tuple[int, list[WorkOrderEntity]]:
        stmt = self._default_stmt.where(WorkOrderModel.device.has(DeviceModel.plant_id == plant_id))

        if work_order_type is not None:
            stmt = stmt.where(
                WorkOrderModel.maintenance_rule.has(
                    MaintenanceRuleModel.work_order_type == work_order_type
                )
            )

        if status is not None:
            stmt = stmt.where(WorkOrderModel.status.in_(status))

        if date_filter_type is not None:
            if date_filter_type == "dispatched_at":
                if start_at is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at >= start_at)
                if end_at is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at <= end_at)
            elif date_filter_type == "expect_completed_at":
                if start_at is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at >= start_at)
                if end_at is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at <= end_at)

        if search is not None:
            stmt = stmt.where(
                WorkOrderModel.search_vector.cosine_distance(self.embed_provider.embed(search))
                < 0.3
            )

        if is_completed is not None:
            stmt = stmt.where(
                WorkOrderModel.completed_at.isnot(None)
                if is_completed
                else WorkOrderModel.completed_at.is_(None)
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
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderEntity] | tuple[int, list[WorkOrderEntity]]:
        stmt = (
            self._default_stmt.join(WorkOrderModel.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if work_order_type is not None:
            stmt = stmt.where(
                WorkOrderModel.maintenance_rule.has(
                    MaintenanceRuleModel.work_order_type == work_order_type
                )
            )

        if status is not None:
            stmt = stmt.where(WorkOrderModel.status.in_(status))

        if date_filter_type is not None:
            if date_filter_type == "dispatched_at":
                if start_at is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at >= start_at)
                if end_at is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at <= end_at)
            elif date_filter_type == "expect_completed_at":
                if start_at is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at >= start_at)
                if end_at is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at <= end_at)

        if search is not None:
            stmt = stmt.where(
                WorkOrderModel.search_vector.cosine_distance(self.embed_provider.embed(search))
                < 0.3
            )

        if is_completed is not None:
            stmt = stmt.where(
                WorkOrderModel.completed_at.isnot(None)
                if is_completed
                else WorkOrderModel.completed_at.is_(None)
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_maintenance_rule_id(
        self, maintenance_rule_id: GenericUUID
    ) -> list[WorkOrderEntity]:
        stmt = self._default_stmt.where(WorkOrderModel.maintenance_rule_id == maintenance_rule_id)
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: WorkOrderEntity) -> WorkOrderModel:
        embedding = self.embed_provider.embed(
            f"{entity.id} {entity.maintenance_rule_id} {entity.device.name or ''} {entity.info.info or ''} {entity.info.remark or ''} {entity.assignee or ''} {entity.created_event.trigger_name if entity.created_event else ''}"
        )
        if (
            instance := self._session.get(
                WorkOrderModel, entity.id, execution_options={"skip_filter": False}
            )
        ) is None:
            instance = WorkOrderModel(
                id=entity.id,
                type=entity.type,
                status=entity.status,
                device_id=entity.device.id,
                info=entity.info.info,
                remark=entity.info.remark,
                dispatched_at=entity.process_life_cycle.dispatched_at,
                started_at=entity.process_life_cycle.started_at,
                expect_completed_at=entity.process_life_cycle.expect_completed_at,
                completed_at=entity.process_life_cycle.completed_at,
                cancelled_at=entity.process_life_cycle.cancelled_at,
                cancelled_message=entity.process_life_cycle.cancelled_message,
                assignee=entity.assignee,
                search_vector=embedding,
                maintenance_rule_id=entity.maintenance_rule_id,
                pictures=[
                    WorkOrderPictureModel(id=picture_id) for picture_id in entity.picture_ids or []
                ],
            )
        else:
            instance.type = entity.type
            instance.status = entity.status
            instance.device_id = entity.device.id
            instance.info = entity.info.info
            instance.remark = entity.info.remark
            instance.dispatched_at = entity.process_life_cycle.dispatched_at
            instance.started_at = entity.process_life_cycle.started_at
            instance.expect_completed_at = entity.process_life_cycle.expect_completed_at
            instance.completed_at = entity.process_life_cycle.completed_at
            instance.cancelled_at = entity.process_life_cycle.cancelled_at
            instance.cancelled_message = entity.process_life_cycle.cancelled_message
            instance.assignee = entity.assignee
            instance.search_vector = embedding
            instance.maintenance_rule_id = entity.maintenance_rule_id
            instance.pictures = [
                WorkOrderPictureModel(id=picture_id) for picture_id in entity.picture_ids or []
            ]
        return instance

    @override
    async def _model_to_entity(self, model: WorkOrderModel) -> WorkOrderEntity:
        audit_logs = await self.get_event_history(GenericUUID(model.id.hex))
        created_by_ids = [getattr(log, "created_by_id", None) for log in audit_logs]
        stmt = select(UserModel).where(UserModel.id.in_(created_by_ids))
        users = self._session.scalars(stmt).all()
        user_map: dict[UUID, str] = {user.id: user.name for user in users}

        return WorkOrderEntity(
            _version=len(audit_logs),
            id=GenericUUID(model.id.hex),
            type=WorkOrderType(model.type),
            device=DeviceEntity(id=GenericUUID(model.device_id.hex), name=model.device.name),
            status=WorkOrderStatus(model.status),
            info=WorkOrderInfo(info=model.info, remark=model.remark),
            process_life_cycle=ProcessLifeCycle(
                dispatched_at=model.dispatched_at,
                started_at=model.started_at,
                expect_completed_at=model.expect_completed_at,
                completed_at=model.completed_at,
                cancelled_at=model.cancelled_at,
                cancelled_message=model.cancelled_message,
            ),
            assignee=model.assignee,
            maintenance_rule_id=GenericUUID(model.maintenance_rule_id.hex),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
            picture_ids=[GenericUUID(picture.id.hex) for picture in model.pictures],
            audit_logs=[
                AuditLogEntity(
                    id=audit_log.id,
                    event_type=audit_log.event_type,
                    occurred_on=audit_log.occurred_on,
                    trigger_name=user_map.get(audit_log.created_by_id, None)
                    if audit_log.created_by_id is not None
                    else None,
                    message=getattr(audit_log, "message", None),
                )
                for audit_log in audit_logs
            ],
        )
