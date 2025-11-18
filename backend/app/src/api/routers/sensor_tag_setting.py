from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateSensorTagCommand,
    DeleteSensorTagCommand,
    UpdateSensorTagCommand,
)
from src.modules.iot_infra.application.queries import GetPlantSensorTagsQuery, GetSensorTagQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.sensor_tag_setting import CreateSensorTag, SensorTagInfo, SensorTagResponse, UpdateSensorTag

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/sensor_tags",
    summary="取得案場下所有感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[SensorTagInfo],
)
async def get_sensor_tags_by_plant(
    plant_id: GenericUUID,
    pagination: PaginationQueryDep,
    application: ApplicationDep,
):
    query = GetPlantSensorTagsQuery(plant_id=plant_id)
    total, sensor_tags = await application.execute_query(query, pagination)
    return PaginationResponse[SensorTagInfo](
        **asdict(pagination),
        total=total,
        items=[SensorTagInfo(**asdict(sensor_tag)) for sensor_tag in sensor_tags],
    )


@router.get(
    "/sensor_tags/{sensor_tag_id}",
    summary="取得特定感測器資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=SensorTagResponse,
)
async def get_single_sensor_tag(sensor_tag_id: GenericUUID, application: ApplicationDep):
    query = GetSensorTagQuery(sensor_tag_id=sensor_tag_id)
    sensor_tag = await application.execute_query(query)
    return SensorTagResponse(**asdict(sensor_tag))


@router.post(
    "/sensor_tags",
    summary="建立感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_sensor_tag"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_sensor_tag(data: CreateSensorTag, application: ApplicationDep):
    command = CreateSensorTagCommand(**data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/sensor_tags/{sensor_tag_id}",
    summary="更新感測器綁定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_sensor_tag"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_sensor_tag(sensor_tag_id: GenericUUID, data: UpdateSensorTag, application: ApplicationDep):
    command = UpdateSensorTagCommand(sensor_tag_id=sensor_tag_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/sensor_tags/{sensor_tag_id}",
    summary="刪除感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_sensor_tag"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_sensor_tag(sensor_tag_id: GenericUUID, application: ApplicationDep):
    command = DeleteSensorTagCommand(sensor_tag_id=sensor_tag_id)
    await application.execute_command(command)
