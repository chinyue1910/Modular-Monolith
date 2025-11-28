from ipaddress import IPv4Address
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.authentication.dependencies import OAuth2ProviderDep
from src.modules.shared.application.providers import CacheProvider, EventBus
from src.seedwork.application.queries import PaginationQuery
from src.seedwork.infrastructure.database import SessionDep
from src.seedwork.domain.value_objects import GenericUUID

from .infrastructure import Application, DependencyProvider, LineBotWebhookProcessor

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


DependencyProviderDep = Annotated[DependencyProvider, Depends(DependencyProvider)]


async def get_application(
    dependency_provider: DependencyProviderDep, session: SessionDep
) -> Application:
    from src.modules.authentication.application import authentication_module
    from src.modules.identity.application import identity_module
    from src.modules.iot_infra.application import iot_infra_module
    from src.modules.time_of_use.application import time_of_use_module
    from src.modules.third_party.application import third_party_module

    application = Application(
        name="Application", dependency_provider=dependency_provider, session=session
    )
    application.include_module(authentication_module)
    application.include_module(identity_module)
    application.include_module(iot_infra_module)
    application.include_module(time_of_use_module)
    application.include_module(third_party_module)

    dependency_provider.add_dependency(EventBus, application)
    return application


ApplicationDep = Annotated[Application, Depends(get_application)]


def authenticate(module_item: str, permissions: list[str] = []):
    async def dependency(
        dependency_provider: DependencyProviderDep,
        oauth2_provider: OAuth2ProviderDep,
        session: SessionDep,
    ):
        dependency_provider.add_dependency(OAuth2Provider, oauth2_provider)

        cache_provider = dependency_provider.get_dependency(CacheProvider)

        module_item_permissions = set()

        account = await oauth2_provider.get_account()

        user_id: GenericUUID

        try:
            if cache_provider.get(f"user:{account}:permissions"):
                module_item_permissions = cache_provider.get_set(f"user:{account}:permissions")
                user_id = GenericUUID(cache_provider.get(f"user:{account}:id"))
            else:
                current_user = await oauth2_provider.get_current_user()
                user_id = current_user.id
                module_item_permissions = set(current_user.permissions)
                cache_provider.add_to_set(
                    f"user:{current_user.account}:permissions", *module_item_permissions
                )
                cache_provider.expire(f"user:{current_user.account}:permissions", 60 * 60 * 24)
                cache_provider.set(
                    f"user:{current_user.account}:id", current_user.id.hex, 60 * 60 * 24
                )
                cache_provider.expire(f"user:{current_user.account}:id", 60 * 60 * 24)
        except Exception:
            current_user = await oauth2_provider.get_current_user()
            module_item_permissions = set(current_user.permissions)
            user_id = current_user.id

        if (
            len(permissions)
            and not {f"{module_item}:{permission}" for permission in permissions}
            & module_item_permissions
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Permission denied"
            )

        session.info["user_id"] = user_id

    return dependency


def get_line_webhook_processor(
    application: ApplicationDep, proxy_header_host: ProxyHeaderHostDep
) -> LineBotWebhookProcessor:
    return LineBotWebhookProcessor(application, proxy_header_host)


LineBotWebhookProcessorDep = Annotated[LineBotWebhookProcessor, Depends(get_line_webhook_processor)]
