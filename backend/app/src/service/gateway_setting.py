from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status

from src.database import SessionDep
from src.repository import GatewayRepositoryDep, PlantRepositoryDep, UserRepositoryDep
from src.utils import LogManager
from backend.app.src.api.schemas.system_setting import CreateGateway, UpdateGateway

if TYPE_CHECKING:
    from src.model import Gateway, User


@LogManager.function()
class GatewaySettingService:
    def __init__(
        self,
        session: SessionDep,
        plant_repository: PlantRepositoryDep,
        user_repository: UserRepositoryDep,
        gateway_repository: GatewayRepositoryDep,
    ):
        self.session = session
        self.plant_repository = plant_repository
        self.user_repository = user_repository
        self.gateway_repository = gateway_repository

    async def access_check(self, gateway_id: int, current_user: "User") -> "Gateway":
        gateway = await self.gateway_repository.get_by_id(gateway_id)
        if not gateway:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gateway 不存在")

        plants_enabled = {plant.id for role in current_user.active_roles for plant in role.plants}
        if gateway.plant_id not in plants_enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="無權限存取此 Gateway",
            )

        return gateway

    async def create_gateway(self, plant_id: int, data: CreateGateway) -> "Gateway":
        gateway = await self.gateway_repository.create({**data.model_dump(), "plant_id": plant_id})
        self.session.commit()
        return gateway

    async def update_gateway(
        self, gateway_id: int, data: UpdateGateway, current_user: "User"
    ) -> "Gateway":
        gateway = await self.access_check(gateway_id=gateway_id, current_user=current_user)
        await self.gateway_repository.update(gateway, data.model_dump(exclude_none=True))
        self.session.commit()
        return gateway

    async def delete_gateway(self, gateway_id: int, current_user: "User"):
        gateway = await self.access_check(gateway_id=gateway_id, current_user=current_user)

        if len(gateway.devices) > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="無法刪除 Gateway，因為它仍然有關聯的設備",
            )

        await self.gateway_repository.delete(gateway_id)
        self.session.commit()


GatewaySettingServiceDep = Annotated[GatewaySettingService, Depends(GatewaySettingService)]
