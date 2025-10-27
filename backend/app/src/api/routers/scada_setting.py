import re
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse

from src.modules.iot_infra.application.commands import (
    CreateScadaCommand,
    DeleteScadaCommand,
    UpdateScadaCommand,
)
from src.modules.iot_infra.application.queries import GetPlantScadasQuery, GetScadaQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.scada_setting import (
    CreateScada,
    ScadaInfo,
    ScadaModuleInfo,
    ScadaResponse,
    UpdateScada,
)

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/scadas",
    summary="取得所有 scada 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[ScadaInfo],
)
async def get_all_scadas(
    plant_id: GenericUUID, application: ApplicationDep, pagination: PaginationQueryDep
):
    query = GetPlantScadasQuery(plant_id=plant_id)
    total, scadas = await application.execute_query(query, pagination=pagination)
    return PaginationResponse[ScadaInfo](
        **asdict(pagination),
        total=total,
        items=[ScadaInfo(**asdict(scada)) for scada in scadas],
    )


@router.get(
    "/scadas/{scada_id}",
    summary="取得 scada 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=ScadaResponse,
)
async def get_single_scada(scada_id: GenericUUID, application: ApplicationDep):
    query = GetScadaQuery(scada_id=scada_id)
    scada = await application.execute_query(query)
    return ScadaResponse(**asdict(scada))


@router.post(
    "/plants/{plant_id}/scadas",
    summary="建立 scada",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_scada"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_scada(plant_id: GenericUUID, application: ApplicationDep, data: CreateScada):
    command = CreateScadaCommand(**data.model_dump(), plant_id=plant_id)
    await application.execute_command(command)


@router.patch(
    "/scadas/{scada_id}",
    summary="更新 scada",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_scada"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_scada(scada_id: GenericUUID, application: ApplicationDep, data: UpdateScada):
    command = UpdateScadaCommand(**data.model_dump(), scada_id=scada_id)
    await application.execute_command(command)


@router.delete(
    "/scadas/{scada_id}",
    summary="刪除 scada",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_scada"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_scada(scada_id: GenericUUID, application: ApplicationDep):
    command = DeleteScadaCommand(scada_id=scada_id)
    await application.execute_command(command)


@router.get(
    "/scadas/{scada_id}/images/{image_id}",
    summary="取得 scada 圖片",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_scada_image(scada_id: GenericUUID, image_id: str, application: ApplicationDep):
    return await scada_setting_service.get_scada_image(
        scada_id=scada_id, image_id=image_id, current_user=current_user
    )


@router.post(
    "/scadas/{scada_id}/images/{image_id}",
    summary="上傳 scada 圖片",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_scada"]))],
    status_code=status.HTTP_201_CREATED,
)
async def upload_scada_image(
    scada_id: UUID,
    application: ApplicationDep,
    image_id: int,
    file: UploadFile,
    current_user_id: CurrentUserDep,
):
    if file.size > 2 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="圖片大小不能超過 2MB")

    if not bool(re.match(r"^image\/\w+$", file.content_type)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="無效的圖片格式")

    await scada_setting_service.upload_scada_image(
        scada_id=scada_id, file=file, image_id=image_id, current_user=current_user
    )


@router.get(
    "/scada_modules", summary="取得所有 scada 模組資訊", response_model=list[ScadaModuleInfo]
)
async def get_all_scada_modules(application: ApplicationDep):
    scada_modules = await scada_setting_service.get_all_scada_modules()
    return scada_modules


@router.get(
    "/scada_modules/{scada_module_id}/images/{image_id}",
    summary="取得 scada 模組圖片",
    response_class=StreamingResponse,
)
async def get_scada_module_image(
    scada_module_id: UUID,
    image_id: int,
    application: ApplicationDep,
):
    return await scada_setting_service.get_scada_module_image(
        scada_module_id=scada_module_id, image_id=image_id
    )


@router.get(
    "/plants/{plant_id}/tags",
    summary="取得 plant 的所有 tags",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[TagInfo],
)
async def get_plant_tags(
    plant_id: UUID,
    application: ApplicationDep,
    plant_setting_service: PlantSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    tags = await scada_setting_service.get_plant_tags(plant_id=plant_id)
    return [TagInfo.from_orm(tag) for tag in tags]
