from datetime import datetime
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from fastapi.encoders import jsonable_encoder

from src.database import SessionDep
from src.utils import LogManager
from src.dependency import CurrentUserDep
from src.repository import PlantRepositoryDep

if TYPE_CHECKING:
    from src.model import Plant, User


@LogManager.function()
class DocumentService:
    def __init__(self, session: SessionDep, plant_repository: PlantRepositoryDep):
        self.session = session
        self.plant_repository = plant_repository

    async def get_all_documents(self, plant_id: int, current_user: "User"):
        plant = await self.plant_repository.get_by_id(id=plant_id)
        return {
            role_document.documet_type: {
                **jsonable_encoder(role_document.document),
                "min": plant.created_at,
                "max": datetime.now(),
            }
            for role in current_user.active_roles
            for role_document in role.document_links
        }.values()

    # @LogManager.function
    # async def get_plant_interval(self, plant_id: int, current_user: "User"):
    #     return {
    #         "min": plant.id.generation_time,
    #         "max": datetime.now(),
    #     }


DocumentServiceDep = Annotated[DocumentService, Depends(DocumentService)]
