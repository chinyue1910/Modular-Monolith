from dataclasses import asdict

from ...domain.entities import User
from ...domain.repositories import RoleRepository, UserRepository
from ..dtos import UserDto, RoleDto, PlantDto


class UserAssembler:
    def __init__(self, role_repository: RoleRepository, user_repository: UserRepository):
        self._role_repository = role_repository
        self._user_repository = user_repository

    async def to_dto(self, user: User) -> UserDto:
        roles = await self._role_repository.get_by_ids(user.role_ids)
        creator = (
            await self._user_repository.get_by_id(user.created_by_id)
            if user.created_by_id
            else None
        )

        return UserDto(
            **asdict(user),
            name=user.profile.name,
            creator=creator.profile.name if creator else None,
            roles=[RoleDto(**asdict(role)) for role in roles],
            plants=[PlantDto(**asdict(plant)) for role in roles for plant in role.scope.plants],
        )
