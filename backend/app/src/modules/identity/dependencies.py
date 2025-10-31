from typing import Annotated

from fastapi import Depends

from .application.assemblers import UserAssembler, RoleAssembler, PermissionAssembler
from .domain.repositories import RoleRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.assemblers import UserAssemblerFactory, RoleAssemblerFactory
from .infrastructure.repositories import SqlAlchemyRoleRepository, SqlAlchemyUserRepository
from .infrastructure.services import AccessPolicy


class IdentityModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(AccessPolicy)],
        user_assembler: Annotated[UserAssembler, Depends(UserAssemblerFactory)],
        role_assembler: Annotated[RoleAssembler, Depends(RoleAssemblerFactory)],
        permission_assembler: Annotated[PermissionAssembler, Depends(PermissionAssembler)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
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
