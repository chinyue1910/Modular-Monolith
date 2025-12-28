from typing import Annotated

from fastapi import Depends, WebSocket
from sqlalchemy.orm import Session

from src.config import email_settings
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.notification.application import notification_module
from src.seedwork.infrastructure.database import get_session

from ..application.assemblers import LineBotAssembler
from ..application.providers import (
    ConnectionProvider,
    EmailProvider,
    LineBotAPIProvider,
    NotifyProvider,
)
from ..domain.repositories import LineBotRepository, UserRepository
from ..domain.services import AccessPolicyService
from .providers import (
    LineBotSDKProvider,
    SMTPEmailProvider,
    WebSocketConnectionProvider,
    WebSocketNotifyProvider,
)
from .repositories import SqlAlchemyLineBotRepository, SqlAlchemyUserRepository


@notification_module.injectable(LineBotRepository)
async def get_line_bot_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyLineBotRepository:
    return SqlAlchemyLineBotRepository(session)


@notification_module.injectable(UserRepository)
async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


@notification_module.injectable(LineBotAPIProvider)
async def get_line_bot_api_provider() -> LineBotSDKProvider:
    return LineBotSDKProvider()


@notification_module.injectable(EmailProvider)
async def get_email_provider() -> SMTPEmailProvider:
    return SMTPEmailProvider(
        host=email_settings.SMTP_HOST,
        port=email_settings.SMTP_PORT,
        user=email_settings.SMTP_USER,
        password=email_settings.SMTP_PASSWORD,
    )


@notification_module.injectable(NotifyProvider)
async def get_notify_provider() -> WebSocketNotifyProvider:
    return WebSocketNotifyProvider(JwtTokenProvider())


NotifyProviderDep = Annotated[NotifyProvider, Depends(get_notify_provider)]


@notification_module.injectable(ConnectionProvider)
async def get_connection_provider(websocket: WebSocket) -> WebSocketConnectionProvider:
    return WebSocketConnectionProvider(websocket)


ConnectionProviderDep = Annotated[ConnectionProvider, Depends(get_connection_provider)]


@notification_module.injectable(LineBotAssembler)
async def get_lint_bot_assembler(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> LineBotAssembler:
    return LineBotAssembler(user_repository=user_repository)


@notification_module.injectable(AccessPolicyService)
async def get_access_policy_service(
    line_bot_repository: Annotated[LineBotRepository, Depends(get_line_bot_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(line_bot_repository=line_bot_repository)
