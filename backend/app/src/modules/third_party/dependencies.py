from typing import Annotated

from fastapi import Depends

from .application.assemblers import LineBotAssembler
from .application.providers import LineBotAPIProvider
from .domain.repositories import LineBotRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.assemblers import LineBotAssemblerFactory
from .infrastructure.providers import LineBotSDKProvider
from .infrastructure.repositories import SqlAlchemyLineBotRepository, SqlAlchemyUserRepository
from .infrastructure.services import AccessPolicy


class ThirdPartyModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(AccessPolicy)],
        line_bot_assembler: Annotated[LineBotAssembler, Depends(LineBotAssemblerFactory)],
        line_bot_api_provider: Annotated[LineBotAPIProvider, Depends(LineBotSDKProvider)],
        line_bot_repository: Annotated[LineBotRepository, Depends(SqlAlchemyLineBotRepository)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            LineBotAssembler: line_bot_assembler,
            LineBotAPIProvider: line_bot_api_provider,
            LineBotRepository: line_bot_repository,
            UserRepository: user_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


ThirdPartyModuleDep = Annotated[ThirdPartyModule, Depends(ThirdPartyModule)]
