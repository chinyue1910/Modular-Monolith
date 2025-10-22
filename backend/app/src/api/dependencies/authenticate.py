from fastapi import HTTPException, status

from src.modules.authentication.application.queries import GetPermissionsQuery
from src.modules.shared.application.providers import CacheProvider, OAuth2Provider
from src.modules.shared.dependencies import OAuth2ProviderDep

from .application import ApplicationDep as EventBusDep
from .dependency_provider import DependencyProviderDep


def authenticate(module_item: str, permissions: list[str] = []):
    async def dependency(
        event_bus: EventBusDep,
        dependency_provider: DependencyProviderDep,
        oauth2_provider: OAuth2ProviderDep,
    ):
        dependency_provider.add_dependency(OAuth2Provider, oauth2_provider)

        cache_provider = dependency_provider.get_dependency(CacheProvider)

        module_item_permissions = set()

        current_user = await oauth2_provider.get_current_user()

        query = GetPermissionsQuery()

        try:
            if cache_provider.get(f"user:{current_user.id}:permissions"):
                module_item_permissions = cache_provider.get_set(
                    f"user:{current_user.id}:permissions"
                )
            else:
                module_item_permissions = {
                    f"{module_item}_{permission.operation_en_name}"
                    for permission in await event_bus.execute_query(query)
                }
                cache_provider.add_to_set(
                    f"user:{current_user.id}:permissions", *module_item_permissions
                )
                cache_provider.expire(f"user:{current_user.id}:permissions", 60 * 60 * 24)
        except Exception:
            module_item_permissions = {
                f"{module_item}:{permission.operation_en_name}"
                for permission in await event_bus.execute_query(query)
            }

        if (
            not {f"{module_item}:{permission}" for permission in permissions}
            & module_item_permissions
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Permission denied"
            )

    return dependency
