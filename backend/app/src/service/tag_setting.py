from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status

from src.database import SessionDep
from src.repository import (
    NodeRepositoryDep,
    PlantRepositoryDep,
    UserRepositoryDep,
    TagRepositoryDep,
)
from backend.app.src.api.schemas.system_setting import BindingTag, UpdateTag
from src.utils import LogManager

if TYPE_CHECKING:
    from src.model import Tag, User, Node


@LogManager.function()
class TagSettingService:
    def __init__(
        self,
        session: SessionDep,
        plant_repository: PlantRepositoryDep,
        user_repository: UserRepositoryDep,
        tag_repository: TagRepositoryDep,
        node_repository: NodeRepositoryDep,
    ):
        self.session = session
        self.plant_repository = plant_repository
        self.user_repository = user_repository
        self.tag_repository = tag_repository
        self.node_repository = node_repository

    async def access_check(self, tag_id: int, current_user: "User") -> "Tag":
        tag = await self.tag_repository.get_by_id(tag_id)
        if not tag:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="設備不存在")

        plants_enabled = {
            plant.plant_uid for role in current_user.active_roles for plant in role.plants
        }
        if tag.plant_uid not in plants_enabled:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="無權限存取此感測器")

        return tag

    async def get_devices_binding_tags_by_plant(self, plant_id: int) -> list["Node"]:
        plant = await self.plant_repository.get_by_id(plant_id)
        return [device for device in plant.nodes if device.is_device and len(device.tags)]

    async def get_unbinding_tags_by_plant(self, plant_id: int) -> list["Tag"]:
        plant = await self.plant_repository.get_by_id(plant_id)
        return [tag for tag in plant.tags if not tag.is_binding]

    async def get_device_binding_tags(self, device_id: int) -> list["Tag"]:
        device = await self.node_repository.get_by_id(device_id)
        return [tag for tag in device.tags if tag.is_binding]

    async def get_single_tag(self, tag_id: int, current_user: "User") -> "Tag":
        tag = await self.access_check(tag_id, current_user)
        if not tag.is_binding:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="感測器未綁定設備")
        return tag

    async def update_tag(self, tag_id: int, update_data: UpdateTag, current_user: "User") -> "Tag":
        tag = await self.access_check(tag_id, current_user)
        if not tag.is_binding:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="感測器未綁定設備")

        device = await self.node_repository.get_by_id(update_data.device_id)
        if not device or not device.is_device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="設備不存在或不是有效設備"
            )

        original_binding_tag = next(
            (original_tag for original_tag in device.tags if original_tag.column == tag.column),
            None,
        )
        if original_binding_tag:
            await self.tag_repository.unlink_device(original_binding_tag.id)

        await self.tag_repository.link_device(tag.id, device)
        self.session.commit()
        return tag

    async def update_device_tags(
        self, device_id: int, data: list[BindingTag], current_user: "User"
    ) -> list["Tag"]:
        await self.node_repository.clear_tags(device_id)

        for tag_data in data:
            tag = await self.access_check(tag_data.tag_id, current_user)
            await self.tag_repository.update(
                tag, {**tag_data.model_dump(exclude={"tag_id"}), "node_id": device_id}
            )
        self.session.commit()
        return (await self.node_repository.get_by_id(device_id)).tags


TagSettingServiceDep = Annotated[TagSettingService, Depends(TagSettingService)]
