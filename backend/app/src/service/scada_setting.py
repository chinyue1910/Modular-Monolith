from fastapi import HTTPException, status, UploadFile, Depends
from fastapi.responses import StreamingResponse
from urllib.parse import quote
import io

from src.utils import LogManager, MinioManager
from typing import TYPE_CHECKING, Annotated
from backend.app.src.api.schemas.scada_setting import CreateScada, UpdateScada
from src.database import SessionDep

from src.repository import (
    ScadaRepositoryDep,
    PlantRepositoryDep,
    ScadaModuleRepositoryDep,
    TagRepositoryDep,
)

if TYPE_CHECKING:
    from src.model import Scada, User, ScadaModule, Tag


@LogManager.function()
class ScadaSettingService:
    def __init__(
        self,
        scada_repository: ScadaRepositoryDep,
        plant_repository: PlantRepositoryDep,
        scada_module_repository: ScadaModuleRepositoryDep,
        tag_repository: TagRepositoryDep,
        session: SessionDep,
    ):
        self.session = session
        self.scada_repository = scada_repository
        self.plant_repository = plant_repository
        self.scada_module_repository = scada_module_repository
        self.tag_repository = tag_repository

    async def access_check(self, scada_id: int, current_user: "User") -> "Scada":
        scada = await self.scada_repository.get_by_id(scada_id)
        if not scada:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scada 不存在")

        plants_enabled = {plant.id for role in current_user.active_roles for plant in role.plants}
        if scada.plant_id not in plants_enabled:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="無權限存取此 Scada")

        return scada

    async def create_scada(self, plant_id: int, data: CreateScada) -> "Scada":
        scada = await self.scada_repository.create(data.model_dump())
        await self.plant_repository.link_scada(plant_id=plant_id, scada=scada)

        self.session.commit()
        return scada

    async def update_scada(self, scada_id: int, data: UpdateScada, current_user: "User") -> "Scada":
        scada = await self.access_check(scada_id=scada_id, current_user=current_user)
        await self.scada_repository.update(scada=scada, data=data.model_dump(exclude_none=True))
        self.session.commit()
        return scada

    async def delete_scada(self, scada_id: int, current_user: "User"):
        await self.access_check(scada_id=scada_id, current_user=current_user)
        await self.scada_repository.delete(id=scada_id)
        self.session.commit()

    async def get_scada_image(
        self, scada_id: int, image_id: int, current_user: "User"
    ) -> StreamingResponse:
        scada = await self.access_check(scada_id=scada_id, current_user=current_user)
        with MinioManager("scada") as client:
            response = client.get_object(
                bucket_name="scada",
                object_name=f"{scada.id}/{image_id}",
            )

            return StreamingResponse(
                content=response.stream(),
                media_type=response.headers["Content-Type"],
                headers={"Content-Disposition": f"attachment; filename={quote(str(image_id))}"},
            )

    async def upload_scada_image(
        self, scada_id: int, file: UploadFile, image_id: int, current_user: "User"
    ):
        scada = await self.access_check(scada_id=scada_id, current_user=current_user)
        with MinioManager("scada") as client:
            client.put_object(
                bucket_name="scada",
                object_name=f"{scada.id}/{image_id}",
                data=io.BytesIO(await file.read()),
                content_type=file.content_type,
                length=file.size,
            )

    async def get_all_scada_modules(self) -> list["ScadaModule"]:
        scada_modules = await self.scada_module_repository.get_all()
        return scada_modules

    async def get_scada_module_image(
        self, scada_module_id: int, image_id: int
    ) -> StreamingResponse:
        with MinioManager("scada_module") as client:
            response = client.get_object(
                bucket_name="scada_module",
                object_name=f"{scada_module_id}/{image_id}",
            )

            return StreamingResponse(
                content=response.stream(),
                media_type=response.headers["Content-Type"],
                headers={"Content-Disposition": f"attachment; filename={quote(str(image_id))}"},
            )

    async def get_plant_tags(self, plant_id: int) -> list["Tag"]:
        plant = await self.plant_repository.get_by_id(plant_id)
        return [tag for tag in plant.tags]


ScadaSettingServiceDep = Annotated[ScadaSettingService, Depends(ScadaSettingService)]
