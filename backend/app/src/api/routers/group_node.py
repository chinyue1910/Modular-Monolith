from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status
from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.node_group import NodeInfo
from src.seedwork.domain.value_objects import GenericUUID

module_item = Path(__file__).parents[2].name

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
