from typing import Annotated

from fastapi import Depends

from .application.assemblers import UserAssembler, RoleAssembler, PermissionAssembler
from .application.providers import OtpProvider, PasswordProvider
from .domain.repositories import PlantRepository, RoleRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.assemblers import UserAssemblerFactory, RoleAssemblerFactory
from .infrastructure.providers import PasslibPasswordProvider, TotpProvider
from .infrastructure.repositories import (
    SqlAlchemyPlantRepository,
    SqlAlchemyRoleRepository,
    SqlAlchemyUserRepository,
)
from .infrastructure.services import AccessPolicy


class AuthenticationModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(AccessPolicy)],
        user_assembler: Annotated[UserAssembler, Depends(UserAssemblerFactory)],
        role_assembler: Annotated[RoleAssembler, Depends(RoleAssemblerFactory)],
        permission_assembler: Annotated[PermissionAssembler, Depends(PermissionAssembler)],
        password_provider: Annotated[PasswordProvider, Depends(PasslibPasswordProvider)],
        otp_provider: Annotated[OtpProvider, Depends(TotpProvider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            UserAssembler: user_assembler,
            RoleAssembler: role_assembler,
            PermissionAssembler: permission_assembler,
            PasswordProvider: password_provider,
            OtpProvider: otp_provider,
            UserRepository: user_repository,
            RoleRepository: role_repository,
            PlantRepository: plant_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


AuthenticationModuleDep = Annotated[AuthenticationModule, Depends(AuthenticationModule)]
