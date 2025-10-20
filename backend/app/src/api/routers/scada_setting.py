import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse

from ..dependencies import CurrentUserDep, PaginationQueryDep, authenticate, ApplicationDep
from ..schemas.paginate import PaginationResponse
from src.modules.iot_infra.application.queries import GetPlantQuery
from ..schemas.scada_setting import (
    CreateScada,
    ScadaInfo,
    ScadaModuleInfo,
    ScadaResponse,
    TagInfo,
    UpdateScada,
)
from uuid import UUID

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
    plant_id: UUID,
    application: ApplicationDep,
    pagination: PaginationQueryDep[ScadaInfo],
    current_user_id: CurrentUserDep,
):
    query = GetPlantQuery(plant_id=plant_id, current_user_id=current_user_id)
    return await pagination.paginate(query, application)


@router.get(
    "/scadas/{scada_id}",
    summary="取得 scada 資訊",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=ScadaResponse,
)
async def get_single_scada(
    scada_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep
):
    scada = await scada_setting_service.access_check(scada_id=scada_id, current_user=current_user)
    return ScadaResponse.from_orm(scada)


@router.post(
    "/plants/{plant_id}/scadas",
    summary="建立 scada",
    dependencies=[Depends(authenticate(permissions=["create_scada"]))],
    status_code=status.HTTP_201_CREATED,
    response_model=ScadaInfo,
)
async def create_scada(
    plant_id: UUID,
    plant_setting_service: PlantSettingServiceDep,
    application: ApplicationDep,
    data: CreateScada,
    current_user_id: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    scada = await scada_setting_service.create_scada(plant_id=plant_id, data=data)
    return scada


@router.patch(
    "/scadas/{scada_id}",
    summary="更新 scada",
    dependencies=[Depends(authenticate(permissions=["update_scada"]))],
    response_model=ScadaInfo,
)
async def update_scada(
    scada_id: UUID,
    application: ApplicationDep,
    data: UpdateScada,
    current_user_id: CurrentUserDep,
):
    scada = await scada_setting_service.update_scada(
        scada_id=scada_id, data=data, current_user=current_user
    )
    return scada


@router.delete(
    "/scadas/{scada_id}",
    summary="刪除 scada",
    dependencies=[Depends(authenticate(permissions=["delete_scada"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_scada(
    scada_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep
):
    await scada_setting_service.delete_scada(scada_id=scada_id, current_user=current_user)


@router.get(
    "/scadas/{scada_id}/images/{image_id}",
    summary="取得 scada 圖片",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_scada_image(
    scada_id: UUID,
    image_id: int,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    return await scada_setting_service.get_scada_image(
        scada_id=scada_id, image_id=image_id, current_user=current_user
    )


@router.post(
    "/scadas/{scada_id}/images/{image_id}",
    summary="上傳 scada 圖片",
    dependencies=[Depends(authenticate(permissions=["update_scada"]))],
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
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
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
