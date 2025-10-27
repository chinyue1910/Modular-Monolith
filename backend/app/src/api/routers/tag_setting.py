from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateTagCommand,
    DeleteTagCommand,
    UpdateTagCommand,
)
from src.modules.iot_infra.application.queries import GetPlantTagsQuery, GetTagQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.tag_setting import CreateTag, TagInfo, TagResponse, UpdateTag

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/tags",
    summary="取得案場下所有感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[TagInfo],
)
async def get_tags_by_plant(
    plant_id: GenericUUID,
    pagination: PaginationQueryDep,
    application: ApplicationDep,
):
    query = GetPlantTagsQuery(plant_id=plant_id)
    total, tags = await application.execute_query(query, pagination)
    return PaginationResponse[TagInfo](
        **asdict(pagination),
        total=total,
        items=[TagInfo(**asdict(tag)) for tag in tags],
    )


@router.get(
    "/tags/{tag_id}",
    summary="取得特定感測器資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=TagResponse,
)
async def get_single_tag(tag_id: GenericUUID, application: ApplicationDep):
    query = GetTagQuery(tag_id=tag_id)
    tag = await application.execute_query(query)
    return TagResponse(**asdict(tag))


@router.post(
    "/tags",
    summary="建立感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_tag"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_tag(data: CreateTag, application: ApplicationDep):
    command = CreateTagCommand(**data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/tags/{tag_id}",
    summary="更新感測器綁定",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_tag"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_tag(tag_id: GenericUUID, data: UpdateTag, application: ApplicationDep):
    command = UpdateTagCommand(tag_id=tag_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/tags/{tag_id}",
    summary="刪除感測器",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_tag"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_tag(tag_id: GenericUUID, application: ApplicationDep):
    command = DeleteTagCommand(tag_id=tag_id)
    await application.execute_command(command)
