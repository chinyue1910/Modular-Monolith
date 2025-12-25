from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session
from src.config import email_settings
from src.seedwork.dependencies import CoreContainer
from src.seedwork.infrastructure.database import get_session

from .application.assemblers import LineBotAssembler
from .application.providers import (
    EmailProvider,
    LineBotAPIProvider,
    NotifyProvider,
    ConnectionProvider,
)
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from .domain.repositories import LineBotRepository, UserRepository
from .domain.services import AccessPolicyService
from .infrastructure.providers import LineBotSDKProvider, SMTPEmailProvider
from .infrastructure.repositories import SqlAlchemyLineBotRepository, SqlAlchemyUserRepository
from .infrastructure.providers import WebSocketConnectionProvider, WebSocketNotifyProvider


async def get_line_bot_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyLineBotRepository:
    return SqlAlchemyLineBotRepository(session)


async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


async def get_line_bot_api_provider() -> LineBotSDKProvider:
    return LineBotSDKProvider()


async def get_email_provider() -> SMTPEmailProvider:
    return SMTPEmailProvider(
        host=email_settings.SMTP_HOST,
        port=email_settings.SMTP_PORT,
        user=email_settings.SMTP_USER,
        password=email_settings.SMTP_PASSWORD,
    )


async def get_notify_provider() -> WebSocketNotifyProvider:
    return WebSocketNotifyProvider(JwtTokenProvider())


NotifyProviderDep = Annotated[NotifyProvider, Depends(get_notify_provider)]

ConnectionProviderDep = Annotated[ConnectionProvider, Depends(WebSocketConnectionProvider)]


async def get_lint_bot_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> LineBotAssembler:
    return LineBotAssembler(user_repository=user_repository)


async def get_access_policy_service(
    line_bot_repository: Annotated[LineBotRepository, Depends(get_line_bot_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(line_bot_repository=line_bot_repository)


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                AccessPolicyService: Annotated[
                    AccessPolicyService, Depends(get_access_policy_service)
                ],
                LineBotAssembler: Annotated[LineBotAssembler, Depends(get_lint_bot_assembler)],
                LineBotAPIProvider: Annotated[
                    LineBotAPIProvider, Depends(get_line_bot_api_provider)
                ],
                EmailProvider: Annotated[EmailProvider, Depends(get_email_provider)],
                LineBotRepository: Annotated[LineBotRepository, Depends(get_line_bot_repository)],
                UserRepository: Annotated[UserRepository, Depends(get_user_repository)],
                NotifyProvider: Annotated[NotifyProvider, Depends(get_notify_provider)],
                ConnectionProvider: Annotated[
                    ConnectionProvider, Depends(WebSocketConnectionProvider)
                ],
            }
        )
