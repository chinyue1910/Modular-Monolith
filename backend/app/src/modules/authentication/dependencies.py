from typing import Annotated

from fastapi import Depends

from .application.assemblers import RoleAssembler
from .application.providers import OtpProvider, PasswordProvider
from .domain.repositories import PlantRepository, RoleRepository, UserRepository
from .domain.services import AccessPolicyService, UserRoleAssignmentService
from .infrastructure.assemblers import RoleAssemblerFactory
from .infrastructure.providers import PasslibPasswordProvider, TotpProvider
from .infrastructure.repositories import (
    SqlAlchemyPlantRepository,
    SqlAlchemyRoleRepository,
    SqlAlchemyUserRepository,
)
from .infrastructure.services import AccessPolicy, UserRoleAssignment


class AuthenticationModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(AccessPolicy)],
        user_role_assignment_service: Annotated[
            UserRoleAssignmentService, Depends(UserRoleAssignment)
        ],
        role_assembler: Annotated[RoleAssembler, Depends(RoleAssemblerFactory)],
        password_provider: Annotated[PasswordProvider, Depends(PasslibPasswordProvider)],
        otp_provider: Annotated[OtpProvider, Depends(TotpProvider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            UserRoleAssignmentService: user_role_assignment_service,
            RoleAssembler: role_assembler,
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
