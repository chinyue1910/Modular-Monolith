from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateNodeCommand,
    DeleteNodeCommand,
    UpdateNodeCommand,
)
from src.modules.iot_infra.application.queries import (
    GetNodeQuery,
    GetPlantNodesQuery,
    GetPlantSensorTagsQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.group_node import CreateNode, NodeInfo, NodeResponse, UpdateNode, SensorTagInfo
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/nodes",
    summary="取得案場下所有Node",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[NodeInfo],
)
async def get_plant_nodes(
    pagination: PaginationQueryDep, application: ApplicationDep, plant_id: GenericUUID
):
    query = GetPlantNodesQuery(plant_id=plant_id)
    total, nodes = await application.execute_query(query, pagination)
    return PaginationResponse[NodeInfo](
        **asdict(pagination),
        total=total,
        items=[NodeInfo(**asdict(node)) for node in nodes],
    )


@router.get(
    "/plants/{plant_id}/sensor_tags",
    summary="取得案場下所有SensorTag",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_node", "update_node"]))
    ],
    response_model=list[SensorTagInfo],
)
async def get_plant_sensor_tags(plant_id: GenericUUID, application: ApplicationDep):
    query = GetPlantSensorTagsQuery(plant_id=plant_id)
    sensor_tags = await application.execute_query(query)
    return [SensorTagInfo(**asdict(sensor_tag)) for sensor_tag in sensor_tags]


@router.get(
    "/nodes/{node_id}",
    summary="取得單一Node資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=NodeResponse,
)
async def get_node(application: ApplicationDep, node_id: GenericUUID):
    query = GetNodeQuery(node_id=node_id)
    node = await application.execute_query(query)
    return NodeResponse(**asdict(node))


@router.post(
    "plants/{plant_id}/nodes",
    summary="建立Node",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_node"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_node(plant_id: GenericUUID, application: ApplicationDep, data: CreateNode):
    command = CreateNodeCommand(plant_id=plant_id, **data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/nodes/{node_id}",
    summary="更新Node",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_node"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_node(node_id: GenericUUID, application: ApplicationDep, data: UpdateNode):
    command = UpdateNodeCommand(node_id=node_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/nodes/{node_id}",
    summary="刪除Node",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_node"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_node(node_id: GenericUUID, application: ApplicationDep):
    command = DeleteNodeCommand(node_id=node_id)
    await application.execute_command(command)
