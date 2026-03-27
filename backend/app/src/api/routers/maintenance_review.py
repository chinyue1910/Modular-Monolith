from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Body, Depends, Query, status

from src.modules.iot_infra.application.queries import GetPlantDevicesQuery
from src.modules.work_order.application.commands import (
    ApproveMaintenanceRuleCommand,
    CancelMaintenanceRuleCommand,
    CancelWorkOrderCommand,
    RejectMaintenanceRuleCommand,
)
from src.modules.work_order.application.queries import (
    GetMaintenanceRuleAuditLogsQuery,
    GetMaintenanceRuleCancelledInfoQuery,
    GetMaintenanceRuleQuery,
    GetMaintenanceRuleUsersQuery,
    GetPlantApprovedMaintenanceRulesQuery,
    GetPlantCancelledMaintenanceRulesQuery,
    GetPlantRejectedMaintenanceRulesQuery,
    GetPlantUnderReviewMaintenanceRulesQuery,
)
from src.modules.work_order.domain.value_objects import MaintenanceRuleStatus, WorkOrderStatus
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.maintenance_review import (
    ApprovedMaintenanceRuleInfo,
    AuditLogResponse,
    CancelledMaintenanceRuleInfo,
    CancelledMaintenanceRuleResponse,
    CancelMaintenanceRule,
    DeviceInfo,
    MaintenanceRuleResponse,
    RejectedMaintenanceRuleInfo,
    UnderReviewMaintenanceRuleInfo,
    UserInfo,
)
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/devices",
    summary="取得設備列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceInfo],
)
async def get_devices(application: ApplicationDep, plant_id: GenericUUID | None = None):
    query = GetPlantDevicesQuery(plant_id=plant_id)
    devices = await application.execute(query)
    return [DeviceInfo(**asdict(device)) for device in devices]


@router.get(
    "/creators",
    summary="取得創建者列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[UserInfo],
)
async def get_creators(application: ApplicationDep, maintenance_rule_status: MaintenanceRuleStatus):
    query = GetMaintenanceRuleUsersQuery(maintenance_rule_status=maintenance_rule_status)
    users = await application.execute(query)
    return [UserInfo(**asdict(user)) for user in users]


@router.get(
    "/maintenance_rules/under_review",
    summary="取得待審核的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[UnderReviewMaintenanceRuleInfo],
)
async def get_under_review_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    creator_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    search: str | None = None,
):
    query = GetPlantUnderReviewMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=creator_ids,
        start_at=start_at,
        end_at=end_at,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[UnderReviewMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[UnderReviewMaintenanceRuleInfo(**asdict(rule)) for rule in maintenance_rules],
    )


@router.get(
    "/maintenance_rules/rejected",
    summary="取得已拒絕的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[RejectedMaintenanceRuleInfo],
)
async def get_rejected_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    creator_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    date_filter_type: Literal["created_at", "reviewed_at"] | None = None,
    review_filter_type: Literal["overdue", "normal"] | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    search: str | None = None,
):
    query = GetPlantRejectedMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=creator_ids,
        date_filter_type=date_filter_type,
        start_at=start_at,
        end_at=end_at,
        review_filter_type=review_filter_type,
        recurrence_type=recurrence_type,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[RejectedMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[RejectedMaintenanceRuleInfo(**asdict(rule)) for rule in maintenance_rules],
    )


@router.get(
    "/maintenance_rules/approved",
    summary="取得已通過的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[ApprovedMaintenanceRuleInfo],
)
async def get_approved_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    creator_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    date_filter_type: Literal["created_at", "reviewed_at"] | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    search: str | None = None,
):
    query = GetPlantApprovedMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=creator_ids,
        date_filter_type=date_filter_type,
        start_at=start_at,
        end_at=end_at,
        recurrence_type=recurrence_type,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[ApprovedMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[ApprovedMaintenanceRuleInfo(**asdict(rule)) for rule in maintenance_rules],
    )


@router.get(
    "/maintenance_rules/cancelled",
    summary="取得已關閉的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[CancelledMaintenanceRuleInfo],
)
async def get_cancelled_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    creator_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    remain_status: Literal["ongoing", "terminated"] | None = None,
    cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt"] | None = None,
    cancelled_work_orders: int | None = None,
    search: str | None = None,
):
    query = GetPlantCancelledMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=creator_ids,
        recurrence_type=recurrence_type,
        remain_status=remain_status,
        cancelled_work_orders_operator=cancelled_work_orders_operator,
        cancelled_work_orders=cancelled_work_orders,
        start_at=start_at,
        end_at=end_at,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[CancelledMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[
            CancelledMaintenanceRuleInfo(
                **asdict(maintenance_rule),
                cancelled_work_orders=len(
                    [
                        work_order
                        for work_order in maintenance_rule.work_orders
                        if work_order.status == WorkOrderStatus.cancelled
                    ]
                ),
            )
            for maintenance_rule in maintenance_rules
        ],
    )


@router.get(
    "/maintenance_rules/{maintenance_rule_id}/cancelled_info",
    summary="取得已關閉的維護規則詳細信息",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=CancelledMaintenanceRuleResponse,
)
async def get_cancelled_maintenance_rule_detail(
    application: ApplicationDep, maintenance_rule_id: GenericUUID
):
    query = GetMaintenanceRuleCancelledInfoQuery(maintenance_rule_id=maintenance_rule_id)
    cancelled_maintenance_rule = await application.execute(query)
    return CancelledMaintenanceRuleResponse(**asdict(cancelled_maintenance_rule))


@router.get(
    "/maintenance_rules/{maintenance_rule_id}",
    summary="取得維護規則詳細信息",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=MaintenanceRuleResponse,
)
async def get_maintenance_rule_detail(
    application: ApplicationDep, maintenance_rule_id: GenericUUID
):
    query = GetMaintenanceRuleQuery(maintenance_rule_id=maintenance_rule_id)
    maintenance_rule = await application.execute(query)
    return MaintenanceRuleResponse(**asdict(maintenance_rule))


@router.get(
    "/maintenance_rules/{maintenance_rule_id}/audit_logs",
    summary="取得維護規則審核日誌",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[AuditLogResponse],
)
async def get_maintenance_rule_audit_logs(
    application: ApplicationDep, maintenance_rule_id: GenericUUID
):
    query = GetMaintenanceRuleAuditLogsQuery(maintenance_rule_id=maintenance_rule_id)
    audit_logs = await application.execute(query)
    return [AuditLogResponse(**asdict(log)) for log in audit_logs]


@router.post(
    "/maintenance_rules/{maintenance_rule_id}/approve",
    summary="通過維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["review_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def approve_maintenance_rule(application: ApplicationDep, maintenance_rule_id: GenericUUID):
    command = ApproveMaintenanceRuleCommand(maintenance_rule_id=maintenance_rule_id)
    await application.execute(command)


@router.post(
    "/maintenance_rules/{maintenance_rule_id}/reject",
    summary="拒絕維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["review_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def reject_maintenance_rule(
    application: ApplicationDep,
    maintenance_rule_id: GenericUUID,
    message: Annotated[str, Body(embed=True, description="拒絕維護規則的原因")],
):
    command = RejectMaintenanceRuleCommand(maintenance_rule_id=maintenance_rule_id, message=message)
    await application.execute(command)


@router.post(
    "/maintenance_rules/{maintenance_rule_id}/cancel",
    summary="關閉維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["review_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def cancel_maintenance_rule(
    application: ApplicationDep,
    maintenance_rule_id: GenericUUID,
    data: CancelMaintenanceRule,
):
    command = CancelMaintenanceRuleCommand(
        maintenance_rule_id=maintenance_rule_id, message=data.message
    )
    await application.execute(command)
    for work_order in data.cancelled_work_orders:
        command = CancelWorkOrderCommand(work_order_id=work_order.id, message=work_order.message)
        await application.execute(command)
