from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.modules.identity.application import identity_module
from src.seedwork.infrastructure.database import get_session

from ..application.assemblers import PermissionAssembler, RoleAssembler, UserAssembler
from ..domain.repositories import RoleRepository, UserRepository
from ..domain.services import AccessPolicyService
from .repositories import SqlAlchemyRoleRepository, SqlAlchemyUserRepository


@identity_module.injectable(UserRepository)
async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


@identity_module.injectable(RoleRepository)
async def get_role_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyRoleRepository:
    return SqlAlchemyRoleRepository(session)


@identity_module.injectable(AccessPolicyService)
async def get_access_policy_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        user_repository=user_repository,
        role_repository=role_repository,
    )


@identity_module.injectable(RoleAssembler)
async def get_role_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> RoleAssembler:
    return RoleAssembler(user_repository=user_repository)


@identity_module.injectable(UserAssembler)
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


@identity_module.injectable(PermissionAssembler)
async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()
