from fastapi import HTTPException, status, Request, Depends
from fastapi.security import OAuth2PasswordBearer

from .application import ApplicationDep, DependencyProviderDep
from src.modules.shared.application.providers import CacheProvider
from src.modules.authentication.application.providers import CurrentUserProvider
from src.modules.authentication.application.queries import GetPermissionsQuery
from typing import Annotated


def authenticate(module_item: str, permissions: list[str]):
    async def dependency(
        request: Request,
        application: ApplicationDep,
        dependency_provider: DependencyProviderDep,
        token: Annotated[str, Depends(OAuth2PasswordBearer)],
    ):
        cache_provider = dependency_provider.get_dependency(CacheProvider)

        module_item_permissions = set()

        query = GetPermissionsQuery(user_id=current_user_id)

        try:
            if cache_provider.get(f"user:{current_user_id}:permissions"):
                module_item_permissions = cache_provider.get_set(
                    f"user:{current_user_id}:permissions"
                )
            else:
                module_item_permissions = {
                    f"{module_item}_{permission.operation_en_name}"
                    for permission in await application.execute_query(query)
                }
                cache_provider.add_to_set(
                    f"user:{current_user_id}:permissions", *module_item_permissions
                )
                cache_provider.expire(f"user:{current_user_id}:permissions", 60 * 60 * 24)
        except Exception:
            module_item_permissions = {
                f"{module_item}:{permission.operation_en_name}"
                for permission in await application.execute_query(query)
            }

        if (
            not {f"{module_item}:{permission}" for permission in permissions}
            & module_item_permissions
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Permission denied"
            )

    return dependency
