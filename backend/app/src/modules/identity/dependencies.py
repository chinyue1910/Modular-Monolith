from typing import Annotated

from fastapi import Depends

from .application.assemblers import UserAssembler, RoleAssembler, PermissionAssembler
from .domain.repositories import RoleRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.assemblers import UserAssemblerFactory, RoleAssemblerFactory
from .infrastructure.repositories import SqlAlchemyRoleRepository, SqlAlchemyUserRepository
from .infrastructure.services import AccessPolicy
from src.seedwork.infrastructure.database import SessionDep


async def get_user_repository(session: SessionDep) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


async def get_role_repository(session: SessionDep) -> SqlAlchemyRoleRepository:
    return SqlAlchemyRoleRepository(session)


async def get_access_policy_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
) -> AccessPolicy:
    return AccessPolicy(
        user_repository=user_repository,
        role_repository=role_repository,
    )


async def get_user_assembler(
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> UserAssemblerFactory:
    return UserAssemblerFactory(
        role_repository=role_repository,
        user_repository=user_repository,
    )


async def get_role_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> RoleAssemblerFactory:
    return RoleAssemblerFactory(user_repository=user_repository)


async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


class IdentityModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(get_access_policy_service)],
        user_assembler: Annotated[UserAssembler, Depends(get_user_assembler)],
        role_assembler: Annotated[RoleAssembler, Depends(get_role_assembler)],
        permission_assembler: Annotated[PermissionAssembler, Depends(get_permission_assembler)],
        user_repository: Annotated[UserRepository, Depends(get_user_repository)],
        role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            UserAssembler: user_assembler,
            RoleAssembler: role_assembler,
            PermissionAssembler: permission_assembler,
            UserRepository: user_repository,
            RoleRepository: role_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


IdentityModuleDep = Annotated[IdentityModule, Depends(IdentityModule)]
