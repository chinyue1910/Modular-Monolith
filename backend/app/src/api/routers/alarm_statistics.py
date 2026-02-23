from dataclasses import asdict
from pathlib import Path
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status, Body

from src.modules.alarm.application.commands import AcknowledgeAlertRecordCommand
from src.modules.alarm.application.dtos import AlertRuleFormulaDto
from src.modules.alarm.application.queries import GetPlantAlertRecordsQuery, GetAlertRecordDevices
from src.modules.alarm.domain.value_objects import AlertSeverity
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.alarm_statistics import AlertRecordInfo, ObservedValue, DeviceInfo
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/alert_records",
    summary="取得案場下所有告警紀錄",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[AlertRecordInfo],
)
async def get_plant_alert_records(
    pagination: PaginationQueryDep,
    application: ApplicationDep,
    plant_id: GenericUUID | None = None,
    alert_severity: Annotated[
        list[AlertSeverity] | None, Query(..., description="告警等級")
    ] = None,
    device_ids: Annotated[list[GenericUUID] | None, Query(..., description="設備ID")] = None,
    acked_status: bool | None = None,
    start: date | None = None,
    end: date | None = None,
    search: str | None = None,
):
    query = GetPlantAlertRecordsQuery(
        plant_id=plant_id,
        alert_severity=alert_severity,
        device_ids=device_ids,
        acked_status=acked_status,
        start=start,
        end=end,
        search=search,
    )
    total, alert_records = await application.execute(query, pagination)
    return PaginationResponse[AlertRecordInfo](
        **asdict(pagination),
        total=total,
        items=[
            AlertRecordInfo(
                id=alert_record.id,
                alert_severity=alert_record.alert_severity,
                message=alert_record.message,
                code=alert_record.code,
                plant_name=alert_record.plant_name,
                observed_values=[
                    ObservedValue(
                        device_name=observed_value.device_name,
                        data_type=observed_value.data_type,
                        value=observed_value.value,
                    )
                    for observed_value in alert_record.observed_values
                ],
                timestamp=alert_record.timestamp,
                acked=alert_record.acked,
                has_work_order=alert_record.has_work_order,
                acked_at=alert_record.acked_at,
                acked_by_name=alert_record.acked_by_name,
                alert_rule_description=alert_record.alert_rule_description,
                acked_message=alert_record.acked_message,
            )
            for alert_record in alert_records
        ],
    )


@router.get(
    "/devices",
    summary="取得設備列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceInfo],
)
async def get_devices(application: ApplicationDep, plant_id: GenericUUID | None = None):
    query = GetAlertRecordDevices(plant_id=plant_id)
    devices = await application.execute(query)
    return [DeviceInfo(id=device.id, name=device.name) for device in devices]


@router.post(
    "/alert_records/{alert_record_id}",
    summary="確認告警紀錄",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def ack_alert_record(
    alert_record_id: GenericUUID,
    application: ApplicationDep,
    message: Annotated[str, Body(..., description="確認訊息")],
    create_work_order: Annotated[bool, Body(..., description="是否建立工單")],
):
    command = AcknowledgeAlertRecordCommand(
        alert_record_id=alert_record_id, message=message, create_work_order=create_work_order
    )
    await application.execute(command)
