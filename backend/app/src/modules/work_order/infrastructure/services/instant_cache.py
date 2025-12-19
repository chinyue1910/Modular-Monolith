from datetime import datetime
from typing import Literal, overload, override

import jieba  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql.ext import to_tsvector
from sqlalchemy.orm import Session
from sqlalchemy.sql.selectable import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Node as DeviceModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...application.dtos import WorkOrderDto
from ...application.services import InstantCacheService
from ...domain.entities import WorkOrder as WorkOrderEntity
from ...domain.repositories import WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus
from ..models import MaintainRule as MaintainRuleModel
from ..models import WorkOrderInstantCache


class InstantCache(InstantCacheService):
    def __init__(
        self,
        work_order_repository: WorkOrderRepository,
        session: Session,
    ) -> None:
        super().__init__(work_order_repository)
        self._session: Session = session

    async def _paginate(
        self, stmt: Select[tuple[WorkOrderInstantCache]], page: int = 1, size: int = 10
    ) -> tuple[int, list[WorkOrderInstantCache]]:
        total_stmt = select(func.count()).select_from(stmt.subquery())
        items_stmt = stmt.offset((page - 1) * size).limit(size)

        total = self._session.scalar(total_stmt) or 0
        items = list(self._session.scalars(items_stmt).unique().all())
        return total, items

    @override
    async def can_access_work_order_cached(
        self, cache_work_order_id: GenericUUID, current_user_id: GenericUUID
    ) -> WorkOrderDto:
        work_orders_cache = await self.get_by_user_id(user_id=current_user_id)

        work_order_cache = next(
            (
                work_order
                for work_order in work_orders_cache
                if work_order.id == cache_work_order_id
            ),
            None,
        )
        if not work_order_cache:
            raise ApplicationException("Work order not found", 404)

        return work_order_cache

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
        stmt = select(WorkOrderInstantCache).where(
            WorkOrderInstantCache.device.has(DeviceModel.plant_id == plant_id.hex)
        )

        if status is not None:
            for cache_status in status:
                match cache_status:
                    case WorkOrderStatus.scheduled:
                        stmt = stmt.where(WorkOrderInstantCache.dispatch_at > datetime.now())
                    case WorkOrderStatus.pending:
                        stmt = stmt.where(WorkOrderInstantCache.dispatch_at <= datetime.now())

        if date_filter_type is not None:
            if start_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCache.dispatch_at >= start_datetime)
            if end_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCache.dispatch_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderInstantCache.search_vector.op("@@")(func.plainto_tsquery("simple", search))
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_dto(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_dto(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatch_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
        stmt = (
            select(WorkOrderInstantCache)
            .join(WorkOrderInstantCache.device)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(RoleModel.users.any(UserModel.id == user_id.hex), RoleModel.active.is_(True))
        )

        if status is not None:
            for cache_status in status:
                match cache_status:
                    case WorkOrderStatus.scheduled:
                        stmt = stmt.where(WorkOrderInstantCache.dispatch_at > datetime.now())
                    case WorkOrderStatus.pending:
                        stmt = stmt.where(WorkOrderInstantCache.dispatch_at <= datetime.now())

        if date_filter_type is not None:
            if start_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCache.dispatch_at >= start_datetime)
            if end_datetime is not None:
                stmt = stmt.where(WorkOrderInstantCache.dispatch_at <= end_datetime)

        if search is not None:
            stmt = stmt.where(
                WorkOrderInstantCache.search_vector.op("@@")(func.plainto_tsquery("simple", search))
            )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_dto(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_dto(instance) for instance in instances]

    @override
    async def add(
        self,
        maintain_rule_id: GenericUUID,
        recurrence_at: datetime,
        dispatch_at: datetime,
        device_id: GenericUUID,
        info: str,
        remark: str | None = None,
    ) -> None:
        device = self._session.scalar(select(DeviceModel).where(DeviceModel.id == device_id))
        maintain_rule = self._session.scalar(
            select(MaintainRuleModel).where(MaintainRuleModel.id == maintain_rule_id)
        )
        if maintain_rule is None:
            raise ApplicationException("Maintain rule not found", 404)

        content_to_cut = f"{device.name if device else ''} {info or ''} {remark or ''} {maintain_rule.created_by.name if maintain_rule.created_by else ''}"
        segmented_content = " ".join(jieba.cut(content_to_cut))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        work_order_instant_cache_id = GenericUUID.next_id()
        instance = WorkOrderInstantCache(
            id=work_order_instant_cache_id,
            recurrence_at=recurrence_at,
            dispatch_at=dispatch_at,
            info=info,
            remark=remark,
            device_id=device_id,
            maintain_rule_id=maintain_rule_id,
            search_vector=to_tsvector(
                "simple", f"{segmented_content} {work_order_instant_cache_id} {maintain_rule_id}"
            ),
        )
        self._session.add(instance)

    @override
    async def materialized(self, cache_work_order_id: GenericUUID) -> WorkOrderEntity:
        if not await self.is_cached(cache_work_order_id):
            raise ApplicationException("cache work order already been materialized", 404)

        instance = self._session.scalar(
            select(WorkOrderInstantCache).where(WorkOrderInstantCache.id == cache_work_order_id)
        )
        if instance is None:
            raise ApplicationException("cache work order not found", 404)

        maintain_rule = self._session.scalar(
            select(MaintainRuleModel).where(MaintainRuleModel.id == instance.maintain_rule_id)
        )
        if maintain_rule is None:
            raise ApplicationException("Maintain rule not found", 404)

        work_order = WorkOrderEntity.create(
            maintain_rule_id=GenericUUID(instance.maintain_rule_id.hex),
            work_order_type=maintain_rule.work_order_type,
            device_id=GenericUUID(instance.device_id.hex),
            info=instance.info,
            dispatch_at=instance.dispatch_at,
            remark=instance.remark,
        )

        await self._work_order_repository.add(work_order)

        return work_order

    async def _get_dto(self, instance: WorkOrderInstantCache) -> WorkOrderDto:
        return WorkOrderDto(
            id=GenericUUID(instance.id.hex),
            type=instance.maintain_rule.work_order_type,
            status=WorkOrderStatus.scheduled
            if instance.dispatch_at > datetime.now()
            else WorkOrderStatus.pending,
            info=instance.info,
            maintain_rule_id=GenericUUID(instance.maintain_rule_id.hex),
            device_name=instance.device.name,
            plant_name=instance.device.plant.name,
            dispatched_at=instance.dispatch_at,
            created_at=instance.created_at,
            updated_at=instance.updated_at,
            creator=instance.maintain_rule.created_by.name
            if instance.maintain_rule.created_by
            else None,
            is_overdue=datetime.now() > instance.dispatch_at,
            remark=instance.remark,
        )
