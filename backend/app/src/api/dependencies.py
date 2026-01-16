from ipaddress import IPv4Address
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from src.modules.authentication.application.queries import GetCurrentUserQuery, GetPermissionsQuery
from src.modules.shared.infrastructure import CacheProviderDep
from src.seedwork.application.queries import PaginationQuery
from src.seedwork.infrastructure import Application
from src.modules.authentication.application.dtos import CurrentUserDto

from .infrastructure import LineBotWebhookProcessor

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


def get_event_bus(request: Request) -> Application:
    application: Application = request.app.container.application
    application.set_request(request)
    return application


ApplicationDep = Annotated[Application, Depends(get_event_bus)]


def get_line_webhook_processor(
    application: ApplicationDep, proxy_header_host: ProxyHeaderHostDep
) -> LineBotWebhookProcessor:
    return LineBotWebhookProcessor(application, proxy_header_host)


LineBotWebhookProcessorDep = Annotated[LineBotWebhookProcessor, Depends(get_line_webhook_processor)]


async def get_current_user(
    request: Request, application: ApplicationDep, token: Annotated[str, Depends(oauth2_scheme)]
) -> CurrentUserDto:
    query = GetCurrentUserQuery(token=token)
    current_user = await application.execute_query(query)
    request.state.user_id = current_user.id
    return current_user


CurrentUserDep = Annotated[CurrentUserDto, Depends(get_current_user)]


def authenticate(module_item: str, permissions: list[str] | None = None):
    async def dependency(
        request: Request,
        application: ApplicationDep,
        current_user: CurrentUserDep,
        cache_provider: CacheProviderDep,
    ):
        if (
            request.base_url.path
            not in (
                "/authentication/login",
                "/authentication/send-email-verify",
                "/authentication/verify-email",
            )
            and not current_user.is_verified
        ):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email not verified")

        module_item_permissions: set[str] = set()

        try:
            if cache_provider.get(f"user:{current_user.id}:permissions"):
                module_item_permissions = cache_provider.get_set(
                    f"user:{current_user.id}:permissions"
                )
            else:
                query = GetPermissionsQuery(trigger_by_id=current_user.id)
                current_user_permissions = await application.execute_query(query)
                module_item_permissions = set(
                    f"{permission.module_item_en_name}:{permission.operation_en_name}"
                    for permission in current_user_permissions
                )
                cache_provider.add_to_set(
                    f"user:{current_user.id}:permissions", *module_item_permissions
                )
                cache_provider.expire(f"user:{current_user.id}:permissions", 60 * 60 * 24)
                cache_provider.set_value(
                    f"user:{current_user.id}:id", current_user.id.hex, 60 * 60 * 24
                )
        except Exception:
            query = GetPermissionsQuery(trigger_by_id=current_user.id)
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

    return dependency
