import re
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse

from src.modules.iot_infra.application.commands import (
    CreateScadaCommand,
    DeleteScadaCommand,
    UpdateScadaCommand,
    UploadScadaImageCommand,
)
from src.modules.iot_infra.application.queries import (
    GetPlantScadasQuery,
    GetScadaQuery,
    GetScadaImageQuery,
    GetScadaModulesQuery,
    GetScadaModuleImageQuery,
    GetPlantSensorTagsQuery,
)
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.value_objects import FileObject

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.scada_setting import (
    CreateScada,
    ScadaInfo,
    ScadaModuleInfo,
    ScadaModuleItemInfo,
    ScadaResponse,
    UpdateScada,
    SensorTagInfo,
)

module_item = Path(__file__).stem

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
    query = GetScadaImageQuery(scada_id=scada_id, image_id=image_id)
    image_stream = await application.execute_query(query)
    return StreamingResponse(
        content=image_stream.stream,
        media_type=image_stream.content_type,
        headers={"Content-Disposition": f'attachment; filename="{image_stream.filename}"'},
    )


@router.post(
    "/scadas/{scada_id}/images/{image_id}",
    summary="上傳 scada 圖片",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_scada"]))],
    status_code=status.HTTP_201_CREATED,
)
async def upload_scada_image(
    scada_id: GenericUUID, application: ApplicationDep, image_id: str, file: UploadFile
):
    if file.size and file.size > 2 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="圖片大小不能超過 2MB")

    if not file.content_type or not bool(re.match(r"^image\/\w+$", file.content_type)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="無效的圖片格式")

    command = UploadScadaImageCommand(
        scada_id=scada_id,
        image_id=image_id,
        file=FileObject(
            filename=file.filename or "",
            content_type=file.content_type,
            stream=file.file,
            size=file.size or 0,
        ),
    )
    await application.execute_command(command)


@router.get(
    "/scada_modules",
    summary="取得所有 scada 模組資訊",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_scada", "update_scada"]))
    ],
    response_model=list[ScadaModuleInfo],
)
async def get_all_scada_modules(application: ApplicationDep):
    query = GetScadaModulesQuery()
    scada_modules = await application.execute_query(query)
    return [
        ScadaModuleInfo(
            id=module.id,
            module_en_name=module.en_name,
            module_zh_name=module.zh_name,
            scada_module_items=[
                ScadaModuleItemInfo(
                    id=module_item.id,
                    item_en_name=module_item.en_name,
                    item_zh_name=module_item.zh_name,
                    image_name=module_item.image_name,
                )
                for module_item in module.module_items
            ],
        )
        for module in scada_modules
    ]


@router.get(
    "/scada_modules/{scada_module_id}/images/{image_id}",
    summary="取得 scada 模組圖片",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_scada", "update_scada"]))
    ],
    response_class=StreamingResponse,
)
async def get_scada_module_image(
    scada_module_id: GenericUUID,
    image_id: str,
    application: ApplicationDep,
):
    query = GetScadaModuleImageQuery(scada_module_id=scada_module_id, image_id=image_id)
    image_stream = await application.execute_query(query)
    return StreamingResponse(
        content=image_stream.stream,
        media_type=image_stream.content_type,
        headers={"Content-Disposition": f'attachment; filename="{image_stream.filename}"'},
    )


@router.get(
    "/plants/{plant_id}/sensor_tags",
    summary="取得案場下所有SensorTag",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[SensorTagInfo],
)
async def get_plant_sensor_tags(plant_id: GenericUUID, application: ApplicationDep):
    query = GetPlantSensorTagsQuery(plant_id=plant_id)
    sensor_tags = await application.execute_query(query)
    return [SensorTagInfo(**asdict(sensor_tag)) for sensor_tag in sensor_tags]
