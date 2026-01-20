from typing import Annotated

from fastapi import Depends

from src.modules.identity.application import identity_module
from src.seedwork.infrastructure.database import get_generic_session, DataBaseSession

from ..application.assemblers import PermissionAssembler, RoleAssembler, UserAssembler
from ..domain.repositories import RoleRepository, UserRepository
from ..domain.services import AccessPolicyService
from .repositories import SqlAlchemyRoleRepository, SqlAlchemyUserRepository


@identity_module.register_dependency(UserRepository)
async def get_user_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session.connection)


@identity_module.register_dependency(RoleRepository)
async def get_role_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyRoleRepository:
    return SqlAlchemyRoleRepository(session.connection)


@identity_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        user_repository=user_repository,
        role_repository=role_repository,
    )


@identity_module.register_dependency(RoleAssembler)
async def get_role_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> RoleAssembler:
    return RoleAssembler(user_repository=user_repository)


@identity_module.register_dependency(UserAssembler)
async def get_user_assembler(
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    role_assembler: Annotated[RoleAssembler, Depends(get_role_assembler)],
) -> UserAssembler:
    return UserAssembler(
        role_repository=role_repository,
        user_repository=user_repository,
        role_assembler=role_assembler,
    )


@identity_module.register_dependency(PermissionAssembler)
async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()
