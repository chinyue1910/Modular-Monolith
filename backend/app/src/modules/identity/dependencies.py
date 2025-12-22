from typing import Annotated

from fastapi import Depends

from src.seedwork.dependencies import CoreContainer
from src.seedwork.infrastructure.database import get_session
from sqlalchemy.orm import Session

from .application.assemblers import PermissionAssembler, RoleAssembler, UserAssembler
from .domain.repositories import RoleRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.repositories import SqlAlchemyRoleRepository, SqlAlchemyUserRepository


async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


async def get_role_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyRoleRepository:
    return SqlAlchemyRoleRepository(session)


async def get_access_policy_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    role_repository: Annotated[RoleRepository, Depends(get_role_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        user_repository=user_repository,
        role_repository=role_repository,
    )


async def get_role_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> RoleAssembler:
    return RoleAssembler(user_repository=user_repository)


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


async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                AccessPolicyService: Annotated[
                    AccessPolicyService, Depends(get_access_policy_service)
                ],
                UserAssembler: Annotated[UserAssembler, Depends(get_user_assembler)],
                RoleAssembler: Annotated[RoleAssembler, Depends(get_role_assembler)],
                PermissionAssembler: Annotated[
                    PermissionAssembler, Depends(get_permission_assembler)
                ],
                UserRepository: Annotated[UserRepository, Depends(get_user_repository)],
                RoleRepository: Annotated[RoleRepository, Depends(get_role_repository)],
            }
        )
