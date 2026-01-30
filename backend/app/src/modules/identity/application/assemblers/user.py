from ...domain.entities import User
from ...domain.repositories import RoleRepository, UserRepository
from ..dtos import PlantDto, UserDto
from .role import RoleAssembler


class UserAssembler:
    def __init__(
        self,
        role_repository: RoleRepository,
        user_repository: UserRepository,
        role_assembler: RoleAssembler,
    ):
        self._role_repository: RoleRepository = role_repository
        self._user_repository: UserRepository = user_repository
        self._role_assembler: RoleAssembler = role_assembler

    async def to_dto(self, user: User) -> UserDto:
        roles = await self._role_repository.get_by_ids(user.role_ids)
        creator = (
            await self._user_repository.get_by_id(user.created_by_id)
            if user.created_by_id
            else None
        )

        return UserDto(
            id=user.id,
            account=user.account,
            name=user.profile.name,
            email=user.profile.email,
            created_by_id=user.created_by_id,
            creator=creator.profile.name if creator else None,
            roles=[await self._role_assembler.to_dto(role) for role in roles],
            plants=[
                PlantDto(id=plant.id, name=plant.name)
                for role in roles
                for plant in role.scope.plants
            ],
        )
