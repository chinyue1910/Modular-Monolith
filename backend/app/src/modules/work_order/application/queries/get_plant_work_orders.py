import json
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal

import numpy as np
from google import genai
from google.genai.types import EmbedContentConfig

from src.config import default_settings
from src.modules.shared.application.providers import CacheProvider, EmbedProvider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.entities import MaintenanceRule, MaintenanceRuleException
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository, WorkOrderRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import (
    IntervalDaysRule,
    TimesEndRule,
    UntilEndRule,
    WorkOrderStatus,
    WorkOrderType,
)
from ..assemblers import WorkOrderAssembler
from ..dtos import WorkOrderDto

client = genai.Client(api_key=default_settings.GEMINI_API_KEY)


@dataclass(kw_only=True)
class GetPlantWorkOrdersQuery(Query[list[WorkOrderDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    work_order_type: WorkOrderType | None = field(
        default=None, metadata={"description": "工單類型"}
    )
    status: list[WorkOrderStatus] | None = field(
        default_factory=lambda: [
            WorkOrderStatus.scheduled,
            WorkOrderStatus.pending,
            WorkOrderStatus.in_progress,
            WorkOrderStatus.completed,
            WorkOrderStatus.cancelled,
        ],
        metadata={"description": "工單狀態"},
    )
    date_filter_type: Literal["dispatched_at", "expect_completed_at"] | None = field(
        default=None, metadata={"description": "日期過濾類型"}
    )
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})
    start_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "開始時間"}
    )
    end_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "結束時間"}
    )
    is_completed: bool | None = field(default=None, metadata={"description": "是否完成"})
    search: str | None = field(default=None, metadata={"description": "搜索"})

    def __post_init__(self):
        if self.date_filter_type and (self.start_date is None or self.end_date is None):
            raise ValueError(
                "When date_filter_type is provided, both start_date and end_date must be provided"
            )

        if (self.start_date is not None and self.end_date is not None) and (
            self.start_date > self.end_date
        ):
            raise ValueError("start_date cannot be later than end_date")

        if self.start_date:
            self.start_datetime = datetime.combine(self.start_date, datetime.min.time())

        if self.end_date:
            self.end_datetime = datetime.combine(self.end_date, datetime.max.time())


def _get_content_embedding(content: str) -> np.ndarray:
    response = client.models.embed_content(
        model="gemini-embedding-2-preview",
        contents=content,
        config=EmbedContentConfig(output_dimensionality=768),
    )
    assert response.embeddings is not None and response.embeddings[0].values is not None
    return np.array(response.embeddings[0].values)


async def _convert_virtual_work_order_to_dto(
    cache_provider: CacheProvider,
    plant_repository: PlantRepository,
    maintenance_rule: MaintenanceRule,
    recurrence_at: datetime,
    dispatched_at: datetime,
) -> WorkOrderDto:
    plant = await plant_repository.get_by_device_id(maintenance_rule.device.id)

    work_order_id = GenericUUID(
        uuid.uuid5(uuid.UUID(maintenance_rule.id.hex), str(recurrence_at.timestamp())).hex
    )

    _ = cache_provider.set_value(
        f"work_order:{work_order_id}",
        json.dumps(
            {
                "maintenance_rule_id": maintenance_rule.id.hex,
                "recurrence_at": recurrence_at.timestamp(),
                "dispatched_at": dispatched_at.timestamp(),
            }
        ),
    )

    return WorkOrderDto(
        id=work_order_id,
        type=maintenance_rule.work_order_type,
        status=WorkOrderStatus.scheduled,
        info=maintenance_rule.info.info,
        maintenance_rule_id=maintenance_rule.id,
        device_name=maintenance_rule.device.name,
        plant_name=plant.name if plant else None,
        dispatched_at=dispatched_at,
        created_at=recurrence_at,
        updated_at=recurrence_at,
        approved_at=maintenance_rule.review_life_cycle.approved_at,
        creator=maintenance_rule.created_event.trigger_name
        if maintenance_rule.created_event
        else None,
        remark=maintenance_rule.info.remark,
    )


async def _get_virtual_work_orders(
    cache_provider: CacheProvider,
    plant_repository: PlantRepository,
    maintenance_rules: list[MaintenanceRule],
    start_datetime: datetime | None,
    end_datetime: datetime | None,
    search: str | None,
    embed_provider: EmbedProvider,
) -> list[WorkOrderDto]:
    virtual_work_orders: list[WorkOrderDto] = []
    search_vec: np.ndarray | None = None
    if search is not None:
        search_vec = np.array(embed_provider.embed(search))

    for maintenance_rule in maintenance_rules:
        content_vec = np.array(
            embed_provider.embed(
                f"{maintenance_rule.device.name} {maintenance_rule.info.info} {maintenance_rule.info.remark} {maintenance_rule.created_event.trigger_name if maintenance_rule.created_event else ''}".lower()
            )
        )

        if search_vec is not None and (
            np.dot(content_vec, search_vec)
            / (np.linalg.norm(content_vec) * np.linalg.norm(search_vec))
            < 0.7
        ):
            continue

        exception_mapping: dict[datetime, MaintenanceRuleException] = {
            exception.recurrence_at: exception
            for exception in maintenance_rule.maintenance_rule_exceptions
        }

        if maintenance_rule.recurrence_rule is None:
            recurrence_at = maintenance_rule.begin_at
            dispatched_at = maintenance_rule.begin_at

            if (exception := exception_mapping.get(maintenance_rule.begin_at)) is not None:
                if exception.is_cancelled:
                    continue

                dispatched_at = exception.dispatched_at

            if start_datetime and recurrence_at < start_datetime:
                continue

            if end_datetime and recurrence_at > end_datetime:
                continue

            virtual_work_orders.append(
                await _convert_virtual_work_order_to_dto(
                    cache_provider,
                    plant_repository,
                    maintenance_rule,
                    recurrence_at,
                    dispatched_at,
                )
            )

        if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
            recurrence_at = maintenance_rule.begin_at
            dispatched_at = maintenance_rule.begin_at
            if maintenance_rule.end_rule is None:
                running_times = 0
                while running_times < 10:
                    if (exception := exception_mapping.get(recurrence_at)) is not None:
                        if exception.is_cancelled:
                            recurrence_at += maintenance_rule.recurrence_rule.delta
                            continue

                        dispatched_at = exception.dispatched_at

                    if start_datetime and dispatched_at < start_datetime:
                        recurrence_at += maintenance_rule.recurrence_rule.delta
                        continue

                    if end_datetime and dispatched_at > end_datetime:
                        break

                    virtual_work_orders.append(
                        await _convert_virtual_work_order_to_dto(
                            cache_provider,
                            plant_repository,
                            maintenance_rule,
                            recurrence_at,
                            dispatched_at,
                        )
                    )
                    running_times += 1
                    recurrence_at += maintenance_rule.recurrence_rule.delta
                    dispatched_at += maintenance_rule.recurrence_rule.delta

            if isinstance(maintenance_rule.end_rule, UntilEndRule):
                while dispatched_at <= maintenance_rule.end_rule.end_at:
                    if (exception := exception_mapping.get(recurrence_at)) is not None:
                        if exception.is_cancelled:
                            recurrence_at += maintenance_rule.recurrence_rule.delta
                            continue

                        dispatched_at = exception.dispatched_at

                    if start_datetime and dispatched_at < start_datetime:
                        recurrence_at += maintenance_rule.recurrence_rule.delta
                        continue

                    if end_datetime and dispatched_at > end_datetime:
                        break

                    virtual_work_orders.append(
                        await _convert_virtual_work_order_to_dto(
                            cache_provider,
                            plant_repository,
                            maintenance_rule,
                            recurrence_at,
                            dispatched_at,
                        )
                    )
                    recurrence_at += maintenance_rule.recurrence_rule.delta
                    dispatched_at += maintenance_rule.recurrence_rule.delta

            if isinstance(maintenance_rule.end_rule, TimesEndRule):
                for _ in range(maintenance_rule.end_rule.times):
                    if (exception := exception_mapping.get(recurrence_at)) is not None:
                        if exception.is_cancelled:
                            recurrence_at += maintenance_rule.recurrence_rule.delta
                            continue

                        dispatched_at = exception.dispatched_at

                    if start_datetime and dispatched_at < start_datetime:
                        recurrence_at += maintenance_rule.recurrence_rule.delta
                        continue

                    if end_datetime and dispatched_at > end_datetime:
                        break

                    virtual_work_orders.append(
                        await _convert_virtual_work_order_to_dto(
                            cache_provider,
                            plant_repository,
                            maintenance_rule,
                            recurrence_at,
                            dispatched_at,
                        )
                    )
                    recurrence_at += maintenance_rule.recurrence_rule.delta
                    dispatched_at += maintenance_rule.recurrence_rule.delta

    return virtual_work_orders


@work_order_module.register_handler(GetPlantWorkOrdersQuery)
async def get_plant_work_orders(
    query: GetPlantWorkOrdersQuery,
    pagination: PaginationQuery | None,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
    current_user: CurrentUser,
    cache_provider: CacheProvider,
    embed_provider: EmbedProvider,
) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        work_orders = (
            await work_order_repository.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                is_completed=query.is_completed,
            )
            if query.plant_id
            else await work_order_repository.get_by_user_id(
                user_id=current_user.id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                is_completed=query.is_completed,
            )
        )

        if (
            (query.date_filter_type and query.date_filter_type == "expect_completed_at")
            or query.is_completed is not None
            or (query.status and WorkOrderStatus.scheduled not in query.status)
            or (
                query.end_datetime
                and query.end_datetime <= datetime.combine(date.today(), datetime.min.time())
            )
        ):
            return [await work_order_assembler.to_dto(work_order) for work_order in work_orders]

        maintenance_rules = (
            await maintenance_rule_repository.get_plant_virtual_work_order_in_range(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                start_datetime=query.start_datetime,
            )
            if query.plant_id
            else await maintenance_rule_repository.get_user_virtual_work_order_in_range(
                user_id=current_user.id,
                work_order_type=query.work_order_type,
                start_datetime=query.start_datetime,
            )
        )

        virtual_work_orders = await _get_virtual_work_orders(
            plant_repository=plant_repository,
            cache_provider=cache_provider,
            maintenance_rules=maintenance_rules,
            start_datetime=max(
                query.start_datetime,
                datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
            )
            if query.start_datetime
            else datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
            end_datetime=query.end_datetime,
            search=query.search,
            embed_provider=embed_provider,
        )

        return [
            await work_order_assembler.to_dto(work_order) for work_order in work_orders
        ] + virtual_work_orders

    total, work_orders = (
        await work_order_repository.get_by_plant_id(
            plant_id=query.plant_id,
            work_order_type=query.work_order_type,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await work_order_repository.get_by_user_id(
            user_id=current_user.id,
            work_order_type=query.work_order_type,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
    )

    if (
        query.date_filter_type
        and query.date_filter_type == "expect_completed_at"
        or query.is_completed is not None
    ):
        return (
            total,
            [await work_order_assembler.to_dto(work_order) for work_order in work_orders],
        )

    if total == 0:
        maintenance_rules = (
            await maintenance_rule_repository.get_plant_virtual_work_order_in_range(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                start_datetime=query.start_datetime,
            )
            if query.plant_id
            else await maintenance_rule_repository.get_user_virtual_work_order_in_range(
                user_id=current_user.id,
                work_order_type=query.work_order_type,
                start_datetime=query.start_datetime,
            )
        )

        virtual_work_orders = await _get_virtual_work_orders(
            cache_provider=cache_provider,
            plant_repository=plant_repository,
            maintenance_rules=maintenance_rules,
            start_datetime=max(
                query.start_datetime,
                datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
            )
            if query.start_datetime
            else datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
            end_datetime=query.end_datetime,
            search=query.search,
            embed_provider=embed_provider,
        )

        return len(virtual_work_orders), virtual_work_orders[: pagination.size]

    maintenance_rules = (
        await maintenance_rule_repository.get_plant_virtual_work_order_in_range(
            plant_id=query.plant_id,
            work_order_type=query.work_order_type,
            start_datetime=query.start_datetime,
        )
        if query.plant_id
        else await maintenance_rule_repository.get_user_virtual_work_order_in_range(
            user_id=current_user.id,
            work_order_type=query.work_order_type,
            start_datetime=query.start_datetime,
        )
    )

    virtual_work_orders = await _get_virtual_work_orders(
        cache_provider=cache_provider,
        plant_repository=plant_repository,
        maintenance_rules=maintenance_rules,
        start_datetime=max(
            query.start_datetime,
            datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
        )
        if query.start_datetime
        else datetime.combine(date.today() + timedelta(days=1), datetime.min.time()),
        end_datetime=query.end_datetime,
        search=query.search,
        embed_provider=embed_provider,
    )

    # instant_caches 補足該分頁不足的數量
    return (
        total + len(virtual_work_orders),
        [await work_order_assembler.to_dto(work_order) for work_order in work_orders]
        + virtual_work_orders[
            max(0, (pagination.page - 1) * pagination.size - total) : max(
                0, (pagination.page - 1) * pagination.size - total
            )
            + pagination.size
            - len(work_orders)
        ],
    )
