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

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Device as DeviceEntity
from ....domain.entities import WorkOrder as WorkOrderEntity
from ....domain.repositories import WorkOrderRepository
from ....domain.value_objects import ProcessLifeCycle, WorkOrderInfo, WorkOrderStatus, WorkOrderType
from ...models import WorkOrder as WorkOrderModel
from ...models import WorkOrderPicture as WorkOrderPictureModel


class SqlAlchemyWorkOrderRepository(
    WorkOrderRepository, SqlAlchemyGenericRepository[WorkOrderEntity, WorkOrderModel]
):
    orm_model: type[WorkOrderModel] = WorkOrderModel

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderEntity] | tuple[int, list[WorkOrderEntity]]:
        stmt = select(WorkOrderModel).where(
            WorkOrderModel.device.has(DeviceModel.plant_id == plant_id.hex)
        )

        if status is not None:
            stmt = stmt.where(WorkOrderModel.status.in_(status))

        if date_filter_type is not None:
            if date_filter_type == "dispatch_at":
                if start_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at >= start_datetime)
                if end_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at <= end_datetime)
            elif date_filter_type == "expect_completed_at":
                if start_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at >= start_datetime)
                if end_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderModel.search_vector.op("@@")(func.plainto_tsquery("simple", search))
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
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderEntity] | tuple[int, list[WorkOrderEntity]]:
        stmt = (
            select(WorkOrderModel)
            .join(WorkOrderModel.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id.hex),
                RoleModel.active.is_(True),
            )
        )

        if status is not None:
            stmt = stmt.where(WorkOrderModel.status.in_(status))

        if date_filter_type is not None:
            if date_filter_type == "dispatch_at":
                if start_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at >= start_datetime)
                if end_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.dispatched_at <= end_datetime)
            elif date_filter_type == "expect_completed_at":
                if start_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at >= start_datetime)
                if end_datetime is not None:
                    stmt = stmt.where(WorkOrderModel.expect_completed_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderModel.search_vector.op("@@")(func.plainto_tsquery("simple", search))
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_maintain_rule_id(self, maintain_rule_id: GenericUUID) -> list[WorkOrderEntity]:
        stmt = select(WorkOrderModel).where(WorkOrderModel.maintain_rule_id == maintain_rule_id.hex)
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: WorkOrderEntity) -> WorkOrderModel:
        content_to_cut = f"{entity.device.name or ''} {entity.info.info or ''} {entity.info.remark or ''} {entity.assignee or ''} {entity.creator.name if entity.creator else ''}"
        segmented_content = " ".join(jieba.cut(content_to_cut))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        return WorkOrderModel(
            **entity.to_dict(include={"id", "type", "status", "assignee", "maintain_rule_id"}),
            device_id=entity.device.id,
            info=entity.info.info,
            remark=entity.info.remark,
            dispatched_at=entity.process_life_cycle.dispatched_at,
            started_at=entity.process_life_cycle.started_at,
            expect_completed_at=entity.process_life_cycle.expect_completed_at,
            completed_at=entity.process_life_cycle.completed_at,
            cancelled_at=entity.process_life_cycle.cancelled_at,
            cancelled_message=entity.process_life_cycle.cancelled_message,
            search_vector=to_tsvector(
                "simple", f"{segmented_content} {entity.id} {entity.maintain_rule_id}"
            ),
            pictures=[WorkOrderPictureModel(id=picture_id) for picture_id in entity.pictures],
        )

    @override
    async def _model_to_entity(self, model: WorkOrderModel) -> WorkOrderEntity:
        return WorkOrderEntity(
            id=GenericUUID(model.id.hex),
            type=WorkOrderType(model.type),
            device=DeviceEntity(id=GenericUUID(model.device_id.hex)),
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
            maintain_rule_id=GenericUUID(model.maintain_rule_id.hex),
            creator=CreatorEntity(
                id=GenericUUID(model.created_by.id.hex), name=model.created_by.name
            )
            if model.created_by
            else None,
            pictures=[GenericUUID(picture.id.hex) for picture in model.pictures],
        )
