from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from src.modules.iot_infra.application.queries import GetPlantDevicesQuery
from src.modules.work_order.application.commands import (
    CreateMaintenanceRuleCommand,
    DeleteMaintenanceRuleCommand,
    ResubmitMaintenanceRuleCommand,
    RevokeMaintenanceRuleCommand,
    UpdateMaintenanceRuleCommand,
    UpdatePlantNotificationCommand,
)
from src.modules.work_order.application.queries import (
    GetMaintenanceRuleAuditLogsQuery,
    GetMaintenanceRuleCancelledInfoQuery,
    GetMaintenanceRuleQuery,
    GetPlantApprovedMaintenanceRulesQuery,
    GetPlantCancelledMaintenanceRulesQuery,
    GetPlantDraftMaintenanceRulesQuery,
    GetPlantNotificationQuery,
    GetPlantRejectedMaintenanceRulesQuery,
    GetPlantUnderReviewMaintenanceRulesQuery,
)
from src.modules.work_order.domain.value_objects import WorkOrderStatus, WorkOrderType
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, CurrentUserDep, PaginationQueryDep, authenticate
from ..schemas.approval_tracking import (
    ApprovedMaintenanceRuleInfo,
    AuditLogResponse,
    CancelledMaintenanceRuleInfo,
    CancelledMaintenanceRuleResponse,
    CreateMaintenanceRule,
    CreateWorkOrder,
    DeviceInfo,
    DraftMaintenanceRuleInfo,
    MaintenanceRuleResponse,
    PlantNotificationResponse,
    RejectedMaintenanceRuleInfo,
    UnderReviewMaintenanceRuleInfo,
    UpdateMaintenanceRule,
    UpdatePlantNotification,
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
    "/maintenance_rules/under_review",
    summary="取得待審核的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[UnderReviewMaintenanceRuleInfo],
)
async def get_under_review_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    current_user: CurrentUserDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    plant_id: GenericUUID | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    review_filter_type: Literal["overdue", "normal"] | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    search: str | None = None,
):
    query = GetPlantUnderReviewMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=[current_user.id],
        start_at=start_at,
        end_at=end_at,
        review_filter_type=review_filter_type,
        recurrence_type=recurrence_type,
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
    current_user: CurrentUserDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    date_filter_type: Literal["created_at", "reviewed_at"] | None = None,
    search: str | None = None,
):
    query = GetPlantRejectedMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=[current_user.id],
        date_filter_type=date_filter_type,
        start_at=start_at,
        end_at=end_at,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[RejectedMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[RejectedMaintenanceRuleInfo(**asdict(rule)) for rule in maintenance_rules],
    )


@router.get(
    "/maintenance_rules/draft",
    summary="取得草稿的維護規則列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[DraftMaintenanceRuleInfo],
)
async def get_draft_maintenance_rules(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    review_filter_type: Literal["overdue", "normal"] | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    search: str | None = None,
):
    query = GetPlantDraftMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        start_at=start_at,
        end_at=end_at,
        review_filter_type=review_filter_type,
        recurrence_type=recurrence_type,
        search=search,
    )
    total, maintenance_rules = await application.execute(query, pagination)
    return PaginationResponse[DraftMaintenanceRuleInfo](
        **asdict(pagination),
        total=total,
        items=[DraftMaintenanceRuleInfo(**asdict(rule)) for rule in maintenance_rules],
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
    current_user: CurrentUserDep,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
    plant_id: GenericUUID | None = None,
    date_filter_type: Literal["created_at", "reviewed_at"] | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    recurrence_type: Literal["single", "recurring"] | None = None,
    search: str | None = None,
):
    query = GetPlantApprovedMaintenanceRulesQuery(
        plant_id=plant_id,
        device_ids=device_ids,
        created_by_ids=[current_user.id],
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
    current_user: CurrentUserDep,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    device_ids: Annotated[list[GenericUUID] | None, Query()] = None,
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
        created_by_ids=[current_user.id],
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
    "/maintenance_rules",
    summary="新增維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_maintenance_rule"]))
    ],
    status_code=status.HTTP_201_CREATED,
)
async def create_maintenance_rule(
    application: ApplicationDep, create_maintenance_rule: CreateMaintenanceRule
):
    command = CreateMaintenanceRuleCommand(
        title=create_maintenance_rule.title,
        info=create_maintenance_rule.info,
        work_order_type=WorkOrderType.maintenance,
        start_at=create_maintenance_rule.start_at,
        dispatched_at=create_maintenance_rule.dispatched_at,
        device_id=create_maintenance_rule.device_id,
        remark=create_maintenance_rule.remark,
        recurrence_type=create_maintenance_rule.recurrence_type,
        recurrence_period=create_maintenance_rule.recurrence_period,
        recurrence_unit=create_maintenance_rule.recurrence_unit,
        end_rule_type=create_maintenance_rule.end_rule_type,
        end_rule_value=create_maintenance_rule.end_rule_value,
    )
    await application.execute(command)


@router.post(
    "/work_orders",
    summary="新增工單",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_maintenance_rule"]))
    ],
    status_code=status.HTTP_201_CREATED,
)
async def create_maintenance_work_order(
    application: ApplicationDep, create_work_order: CreateWorkOrder
):
    command = CreateMaintenanceRuleCommand(
        title=create_work_order.info,
        info=create_work_order.info,
        work_order_type=WorkOrderType.maintenance,
        start_at=create_work_order.start_at,
        dispatched_at=create_work_order.dispatched_at,
        device_id=create_work_order.device_id,
        remark=create_work_order.remark,
    )
    await application.execute(command)


@router.post(
    "/maintenance_rules/{maintenance_rule_id}/revoke",
    summary="撤回維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_maintenance_rule(application: ApplicationDep, maintenance_rule_id: GenericUUID):
    command = RevokeMaintenanceRuleCommand(maintenance_rule_id=maintenance_rule_id)
    await application.execute(command)


@router.patch(
    "/maintenance_rules/{maintenance_rule_id}",
    summary="更新維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_maintenance_rule(
    application: ApplicationDep, maintenance_rule_id: GenericUUID, data: UpdateMaintenanceRule
):
    command = UpdateMaintenanceRuleCommand(
        maintenance_rule_id=maintenance_rule_id,
        title=data.title,
        info=data.info,
        device_id=data.device_id,
        remark=data.remark,
        start_at=data.start_at,
        dispatched_at=data.dispatched_at,
        recurrence_period=data.recurrence_period,
        recurrence_unit=data.recurrence_unit,
        end_rule_type=data.end_rule_type,
        end_rule_value=data.end_rule_value,
    )
    await application.execute(command)


@router.post(
    "/maintenance_rules/{maintenance_rule_id}/resubmit",
    summary="重新提交維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def resubmit_maintenance_rule(application: ApplicationDep, maintenance_rule_id: GenericUUID):
    command = ResubmitMaintenanceRuleCommand(maintenance_rule_id=maintenance_rule_id)
    await application.execute(command)


@router.delete(
    "/maintenance_rules/{maintenance_rule_id}",
    summary="刪除維護規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["delete_maintenance_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_maintenance_rule(application: ApplicationDep, maintenance_rule_id: GenericUUID):
    command = DeleteMaintenanceRuleCommand(maintenance_rule_id=maintenance_rule_id)
    await application.execute(command)


@router.get(
    "/plants/{plant_id}/notification",
    summary="取得案場通知設定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PlantNotificationResponse,
)
async def get_plant_notification(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantNotificationQuery(plant_id=plant_id)
    plant_notification = await application.execute(query)
    return PlantNotificationResponse(**asdict(plant_notification))


@router.put(
    "/plants/{plant_id}/notification",
    summary="更新案場通知設定",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_plant_notification"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_plant_notification(
    application: ApplicationDep, plant_id: GenericUUID, data: UpdatePlantNotification
):
    command = UpdatePlantNotificationCommand(
        plant_id=plant_id,
        email_notify=data.email_notify,
        line_notify=data.line_notify,
        reject_notify=data.reject_notify,
        dispatch_notify=data.dispatch_notify,
        dispatch_offset_minutes=data.dispatch_offset_minutes,
        dispatch_notify_at=data.dispatch_notify_at,
        overdue_notify=data.overdue_notify,
        overdue_offset_minutes=data.overdue_offset_minutes,
        overdue_notify_at=data.overdue_notify_at,
        cancel_notify=data.cancel_notify,
    )
    await application.execute(command)
