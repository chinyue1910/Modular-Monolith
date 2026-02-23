from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from src.modules.alarm.application.commands import (
    CreateAlertRuleCommand,
    DeleteAlertRuleCommand,
    UpdateAlertRuleCommand,
    UpdatePlantNotificationCommand,
)
from src.modules.alarm.application.dtos import AlertRuleFormulaDto
from src.modules.alarm.application.queries import (
    GetAlertRuleQuery,
    GetPlantAlertRulesQuery,
    GetPlantNotificationQuery,
)
from src.modules.iot_infra.application.queries import (
    GetDeviceCategoriesQuery,
    GetPlantSensorTagsQuery,
)
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.alarm_setting import (
    AlertRuleFormula,
    AlertRuleInfo,
    AlertRuleResponse,
    CreateAlertRule,
    UpdateAlertRule,
    SensorTagInfo,
    UpdatePlantNotification,
    PlantNotificationResponse,
)
from ..schemas.device_setting import DeviceTypeMetadata
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/device_types",
    summary="取得告警規則的設備類型列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceTypeMetadata],
)
async def get_device_types(application: ApplicationDep):
    query = GetDeviceCategoriesQuery()
    device_categories = await application.execute(query)
    return [
        DeviceTypeMetadata(en_name=device_category.en_name, zh_name=device_category.zh_name)
        for device_category in device_categories
    ]


@router.get(
    "/alert_rules",
    summary="取得案場下所有告警規則",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[AlertRuleInfo],
)
async def get_plant_alert_rules(
    pagination: PaginationQueryDep,
    application: ApplicationDep,
    plant_id: GenericUUID | None = None,
    device_types: Annotated[list[DeviceTypeEnum] | None, Query(..., description="設備類型")] = None,
    search: str | None = None,
):
    query = GetPlantAlertRulesQuery(plant_id=plant_id, device_types=device_types, search=search)
    total, alert_rules = await application.execute(query, pagination)
    return PaginationResponse[AlertRuleInfo](
        **asdict(pagination),
        total=total,
        items=[
            AlertRuleInfo(
                id=alert_rule.id,
                name=alert_rule.name,
                alert_severity=alert_rule.alert_severity,
                code=alert_rule.code,
                description=alert_rule.description,
                active=alert_rule.active,
            )
            for alert_rule in alert_rules
        ],
    )


@router.get(
    "/alert_rules/{alert_rule_id}",
    summary="取得單一告警規則資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=AlertRuleResponse,
)
async def get_single_alert_rule(application: ApplicationDep, alert_rule_id: GenericUUID):
    query = GetAlertRuleQuery(alert_rule_id=alert_rule_id)
    alert_rule = await application.execute(query)
    return AlertRuleResponse(
        id=alert_rule.id,
        name=alert_rule.name,
        alert_severity=alert_rule.alert_severity,
        code=alert_rule.code,
        description=alert_rule.description,
        active=alert_rule.active,
        message=alert_rule.message,
        auto_create_work_order=alert_rule.auto_create_work_order,
        condition_strategy=alert_rule.condition_strategy,
        required_consecutive_occurrences=alert_rule.required_consecutive_occurrences,
        delay_between_notifications=alert_rule.delay_between_notifications,
        formulas=[
            AlertRuleFormula(
                sensor_tag_id=formula.sensor_tag_id,
                evaluation_type=formula.evaluation_type,
                operator=formula.operator,
                value=formula.value,
                percentage=formula.percentage,
                offset=formula.offset,
            )
            for formula in alert_rule.formulas
        ],
    )


@router.get(
    "/plants/{plant_id}/sensor_tags",
    summary="取得案場下所有感測器標籤",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[SensorTagInfo],
)
async def get_plant_sensor_tags(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantSensorTagsQuery(plant_id=plant_id)
    sensor_tags = await application.execute(query)
    return [
        SensorTagInfo(
            id=sensor_tag.id,
            name=sensor_tag.name,
            data_type=sensor_tag.data_type,
            topic=sensor_tag.topic,
        )
        for sensor_tag in sensor_tags
    ]


@router.post(
    "/plants/{plant_id}/alert_rules",
    summary="建立告警規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_alert_rule"]))
    ],
    status_code=status.HTTP_201_CREATED,
)
async def create_alert_rule(
    plant_id: GenericUUID, application: ApplicationDep, data: CreateAlertRule
):
    command = CreateAlertRuleCommand(
        plant_id=plant_id,
        **data.model_dump(exclude={"formulas"}),
        formulas=[
            AlertRuleFormulaDto(
                sensor_tag_id=formula.sensor_tag_id,
                evaluation_type=formula.evaluation_type,
                operator=formula.operator,
                value=formula.value,
                percentage=formula.percentage,
                offset=formula.offset,
            )
            for formula in data.formulas
        ],
    )
    await application.execute(command)


@router.patch(
    "/alert_rules/{alert_rule_id}",
    summary="更新告警規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_alert_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_alert_rule(
    alert_rule_id: GenericUUID, application: ApplicationDep, data: UpdateAlertRule
):
    command = UpdateAlertRuleCommand(
        alert_rule_id=alert_rule_id,
        **data.model_dump(exclude={"formulas"}),
        formulas=[
            AlertRuleFormulaDto(
                sensor_tag_id=formula.sensor_tag_id,
                evaluation_type=formula.evaluation_type,
                operator=formula.operator,
                value=formula.value,
                percentage=formula.percentage,
                offset=formula.offset,
            )
            for formula in data.formulas
        ],
    )
    await application.execute(command)


@router.delete(
    "/alert_rules/{alert_rule_id}",
    summary="刪除告警規則",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["delete_alert_rule"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_alert_rule(alert_rule_id: GenericUUID, application: ApplicationDep):
    command = DeleteAlertRuleCommand(alert_rule_id=alert_rule_id)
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
        plant_id=plant_id, email_notify=data.email_notify, line_notify=data.line_notify
    )
    await application.execute(command)
