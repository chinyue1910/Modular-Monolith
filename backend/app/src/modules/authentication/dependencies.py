from typing import Annotated

from fastapi import Depends

from .domain.services import UserHierarchyService
from .application.assemblers import UserAssembler, RoleAssembler
from .application.providers import CurrentUserProvider, OtpProvider, PasswordProvider, TokenProvider
from .domain.repositories import UserRepository
from .infrastructure.providers import (
    FastAPICurrentUserProvider,
    JwtTokenProvider,
    PasslibPasswordProvider,
    TotpProvider,
)
from .infrastructure.services import UserHierarchyServiceImpl
from .infrastructure.repositories import SqlAlchemyUserRepository
from .infrastructure.assemblers import UserAssemblerFactory, RoleAssemblerFactory

class AuthenticationModule:
    def __init__(
        self,
        user_hierarchy_service: Annotated[UserHierarchyService, Depends(UserHierarchyServiceImpl)],
        user_assembler: Annotated[UserAssembler, Depends(UserAssemblerFactory)],
        role_assembler: Annotated[RoleAssembler, Depends(RoleAssemblerFactory)],
        password_provider: Annotated[PasswordProvider, Depends(PasslibPasswordProvider)],
        token_provider: Annotated[TokenProvider, Depends(JwtTokenProvider)],
        otp_provider: Annotated[OtpProvider, Depends(TotpProvider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._dependencies = {
            UserHierarchyService: user_hierarchy_service,
            UserAssembler: user_assembler,
            RoleAssembler: role_assembler,
            PasswordProvider: password_provider,
            TokenProvider: token_provider,
            OtpProvider: otp_provider,
            UserRepository: user_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


AuthenticationModuleDep = Annotated[AuthenticationModule, Depends(AuthenticationModule)]


CurrentUserProviderDep = Annotated[CurrentUserProvider, Depends(FastAPICurrentUserProvider)]
