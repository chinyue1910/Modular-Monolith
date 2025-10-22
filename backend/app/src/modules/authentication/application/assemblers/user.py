from dataclasses import asdict

from ...domain.entities import User
from ...domain.repositories import RoleRepository, PlantRepository
from ..dtos import UserDto, RoleDto, PlantDto


class UserAssembler:
    def __init__(self, role_repository: RoleRepository, plant_repository: PlantRepository):
        self._role_repository = role_repository
        self._plant_repository = plant_repository

    async def to_dto(self, user: User) -> UserDto:
        roles = await self._role_repository.get_by_user_id(user.id)
        plants = await self._plant_repository.get_by_user_id(user.id)

        return UserDto(
            **asdict(user),
            roles=[RoleDto(**asdict(role)) for role in roles],
            plants=[PlantDto(**asdict(plant)) for plant in plants],
        )
