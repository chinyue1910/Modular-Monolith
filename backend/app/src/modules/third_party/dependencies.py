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
from src.seedwork.infrastructure.database import SessionDep


async def get_line_bot_repository(session: SessionDep) -> SqlAlchemyLineBotRepository:
    return SqlAlchemyLineBotRepository(session)


async def get_user_repository(session: SessionDep) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


async def get_line_bot_api_provider() -> LineBotSDKProvider:
    return LineBotSDKProvider()


async def get_lint_bot_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> LineBotAssemblerFactory:
    return LineBotAssemblerFactory(user_repository=user_repository)


async def get_access_policy_service(
    line_bot_repository: Annotated[LineBotRepository, Depends(get_line_bot_repository)],
) -> AccessPolicy:
    return AccessPolicy(line_bot_repository=line_bot_repository)


class ThirdPartyModule:
    def __init__(
        self,
        access_policy_service: Annotated[AccessPolicyService, Depends(get_access_policy_service)],
        line_bot_assembler: Annotated[LineBotAssembler, Depends(get_lint_bot_assembler)],
        line_bot_api_provider: Annotated[LineBotAPIProvider, Depends(get_line_bot_api_provider)],
        line_bot_repository: Annotated[LineBotRepository, Depends(get_line_bot_repository)],
        user_repository: Annotated[UserRepository, Depends(get_user_repository)],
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
