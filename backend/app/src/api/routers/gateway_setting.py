from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Body, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateGatewayCommand,
    UpdateGatewayCommand,
    DeleteGatewayCommand,
)
from src.modules.iot_infra.application.queries import GetGatewayQuery, GetPlantGatewaysQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.gateway_setting import CreateGateway, GatewayInfo, GatewayResponse, UpdateGateway
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/gateways",
    summary="取得案場下所有Gateway",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[GatewayInfo],
)
async def get_gateways(
    pagination: PaginationQueryDep, application: ApplicationDep, plant_id: GenericUUID
):
    query = GetPlantGatewaysQuery(plant_id=plant_id)
    total, gateways = await application.execute_query(query, pagination)
    return PaginationResponse[GatewayInfo](
        **asdict(pagination),
        total=total,
        items=[GatewayInfo(**asdict(gateway)) for gateway in gateways],
    )


@router.get(
    "/gateways/{gateway_id}",
    summary="取得特定Gateway資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=GatewayResponse,
)
async def get_single_gateway(gateway_id: GenericUUID, application: ApplicationDep):
    query = GetGatewayQuery(gateway_id=gateway_id)
    gateway = await application.execute_query(query)
    return GatewayResponse(**asdict(gateway))


@router.post(
    "/gateways",
    summary="建立Gateway",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_gateway"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_gateway(data: CreateGateway, application: ApplicationDep):
    command = CreateGatewayCommand(**data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/gateways/{gateway_id}",
    summary="更新Gateway",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_gateway"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_gateway(gateway_id: GenericUUID, data: UpdateGateway, application: ApplicationDep):
    command = UpdateGatewayCommand(gateway_id=gateway_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/gateways/{gateway_id}",
    summary="刪除Gateway",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_system_setting"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_gateway(gateway_id: GenericUUID, application: ApplicationDep):
    command = DeleteGatewayCommand(gateway_id=gateway_id)
    await application.execute_command(command)
