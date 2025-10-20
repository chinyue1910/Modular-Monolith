from dataclasses import asdict

from ...domain.entities import User
from ...domain.repositories import RoleRepository
from ..dtos import PlantDto, RoleDto, UserDto


class UserAssembler:
    def __init__(self, role_repository: RoleRepository):
        self._role_repository = role_repository

    async def to_dto(self, user: User) -> UserDto:
        roles = await self._role_repository.get_by_user_id(user.id)
        plants = {plant.id: plant for role in roles for plant in role.plants}.values()

        return UserDto(
            **asdict(user),
            roles=[RoleDto(**asdict(role)) for role in roles],
            plants=[PlantDto(**asdict(plant)) for plant in plants],
        )
