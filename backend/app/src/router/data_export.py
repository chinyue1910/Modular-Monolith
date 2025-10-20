from pathlib import Path

from fastapi import APIRouter, Depends
from src.dependency import authenticate, CurrentUserDep
from src.service import DocumentServiceDep, PlantSettingServiceDep
from src.constant import Document
from backend.app.src.api.schemas.data_export import PlantInterval
from src.schema.pagination import PaginationResponse


router = APIRouter(
    prefix=f"/{Path(__file__).stem}",
    tags=[Path(__file__).stem],
    responses={404: {"description": "NotFound"}},
)


@router.get(
    "/documents",
    summary="取得所有檔案資訊",
    dependencies=[Depends(authenticate("view_page"))],
    response_model=list[Document],
)
async def get_all_documents(
    plant_id: int,
    plant_setting_service: PlantSettingServiceDep,
    document_service: DocumentServiceDep,
    current_user: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    return await document_service.get_all_documents(plant_id=plant_id, current_user=current_user)


@router.get(
    "plants/{plant_id}/interval",
    summary="取得案場的開始時間和結束時間",
    dependencies=[Depends(authenticate("view_page"))],
    response_model=PlantInterval,
)
async def get_interval(
    plant_id: int,
    document_service: DocumentServiceDep,
    current_user: CurrentUserDep,
):
    return await document_service.get_plant_interval(plant_id=plant_id, current_user=current_user)
