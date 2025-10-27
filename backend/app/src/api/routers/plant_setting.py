from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreatePlantCommand,
    DeletePlantCommand,
    UpdatePlantCommand,
)
from src.modules.iot_infra.application.queries import GetPlantQuery, GetPlantsQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.plant_setting import CreatePlant, PlantInfo, PlantResponse, UpdatePlant

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants",
    summary="取得所有案場設定資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[PlantInfo],
)
async def get_all_plants(application: ApplicationDep, pagination: PaginationQueryDep):
    query = GetPlantsQuery()
    total, plants = await application.execute_query(query, pagination)
    return PaginationResponse[PlantInfo](
        **asdict(pagination), total=total, items=[PlantInfo(**asdict(plant)) for plant in plants]
    )


@router.get(
    "/plants/{plant_id}",
    summary="取得特定案場設定資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PlantResponse,
)
async def get_single_plant(plant_id: GenericUUID, application: ApplicationDep):
    query = GetPlantQuery(plant_id=plant_id)
    plant = await application.execute_query(query)
    return PlantResponse(**asdict(plant))


@router.post(
    "/plants",
    summary="建立案場設定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_plant"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_plant(data: CreatePlant, application: ApplicationDep):
    command = CreatePlantCommand(**data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/plants/{plant_id}",
    summary="更新案場設定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_plant"]))],
)
async def update_plant(plant_id: GenericUUID, data: UpdatePlant, application: ApplicationDep):
    command = UpdatePlantCommand(plant_id=plant_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/plants/{plant_id}",
    summary="刪除案場設定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_plant"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_plant(plant_id: GenericUUID, application: ApplicationDep):
    command = DeletePlantCommand(plant_id=plant_id)
    await application.execute_command(command)
