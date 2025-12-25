from ipaddress import IPv4Address
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer
from src.modules.authentication.application.queries import GetCurrentUserQuery, GetPermissionsQuery

from src.modules.shared.dependencies import CacheProviderDep
from src.seedwork.application.queries import PaginationQuery
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import get_session

from .infrastructure import Application, LineBotWebhookProcessor

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="authentication/login")

PaginationQueryDep = Annotated[PaginationQuery, Depends()]


def get_nginx_reverse_ip(request: Request):
    if "x-forwarded-for" in request.headers:
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    elif "x-real-ip" in request.headers:
        return request.headers["x-real-ip"]
    else:
        if request.client is not None:
            return IPv4Address(request.client.host)
        else:
            return IPv4Address("127.0.0.1")


NginxDep = Annotated[IPv4Address, Depends(get_nginx_reverse_ip)]


def get_proxy_header_host(request: Request):
    if "x-forwarded-proto" in request.headers:
        return request.headers["x-forwarded-proto"] + "://" + request.headers["host"]
    else:
        return request.url.scheme + "://" + request.headers["host"]


ProxyHeaderHostDep = Annotated[str, Depends(get_proxy_header_host)]


def get_event_bus(
    request: Request, session: Annotated[Session, Depends(get_session)]
) -> Application:
    application: Application = request.app.container.application
    application.set_request_session(session, request)
    return application


ApplicationDep = Annotated[Application, Depends(get_event_bus)]


def get_line_webhook_processor(
    application: ApplicationDep, proxy_header_host: ProxyHeaderHostDep
) -> LineBotWebhookProcessor:
    return LineBotWebhookProcessor(application, proxy_header_host)


LineBotWebhookProcessorDep = Annotated[LineBotWebhookProcessor, Depends(get_line_webhook_processor)]


async def get_current_user(
    application: ApplicationDep,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> GenericUUID:
    query = GetCurrentUserQuery(token=token)
    return await application.execute_query(query)


CurrentUserDep = Annotated[GenericUUID, Depends(get_current_user)]


def authenticate(module_item: str, permissions: list[str] | None = None):
    async def dependency(
        application: ApplicationDep,
        current_user: CurrentUserDep,
        cache_provider: CacheProviderDep,
        session: Annotated[Session, Depends(get_session)],
    ):
        module_item_permissions: set[str] = set()

        try:
            if cache_provider.get(f"user:{current_user}:permissions"):
                module_item_permissions = cache_provider.get_set(f"user:{current_user}:permissions")
            else:
                query = GetPermissionsQuery(trigger_by_id=current_user)
                current_user_permissions = await application.execute_query(query)
                module_item_permissions = set(
                    f"{permission.module_item_en_name}:{permission.operation_en_name}"
                    for permission in current_user_permissions
                )
                cache_provider.add_to_set(
                    f"user:{current_user}:permissions", *module_item_permissions
                )
                cache_provider.expire(f"user:{current_user}:permissions", 60 * 60 * 24)
                cache_provider.set_value(f"user:{current_user}:id", current_user.hex, 60 * 60 * 24)
                cache_provider.expire(f"user:{current_user}:id", 60 * 60 * 24)
        except Exception:
            query = GetPermissionsQuery(trigger_by_id=current_user)
            current_user_permissions = await application.execute_query(query)
            module_item_permissions = set(
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in current_user_permissions
            )

        if (
            permissions
            and not {f"{module_item}:{permission}" for permission in permissions}
            & module_item_permissions
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Permission denied"
            )

        session.info["user_id"] = current_user

    return dependency
