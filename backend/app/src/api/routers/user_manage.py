from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.authentication.application.commands import (
    CreateUserCommand,
    DeleteUserCommand,
    ResetPasswordCommand,
    UpdateUserCommand,
)
from src.modules.authentication.application.queries import (
    GetDescendantsQuery,
    GetUserQuery,
    GetCreatedRolesQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.user_manage import CreateUser, ResetPassword, UpdateUser, UserInfo, UserResponse
from ..schemas.plant_setting import PlantInfo
from ..schemas.role_setting import RoleInfo

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "users",
    summary="取得全部帳號資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[UserInfo],
)
async def get_all_users(
    application: ApplicationDep, pagination: PaginationQueryDep, user_id: GenericUUID
):
    query = GetDescendantsQuery(user_id=user_id)
    total, users = await application.execute_query(query, pagination)
    return PaginationResponse[UserInfo](
        **asdict(pagination),
        total=total,
        items=[
            UserInfo(
                **asdict(user),
                plants=[PlantInfo(**asdict(plant)) for plant in user.plants],
                roles=[RoleInfo(**asdict(role)) for role in user.roles],
            )
            for user in users
        ],
    )


@router.get(
    "/users/{user_id}",
    summary="取得帳號資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=UserResponse,
)
async def get_single_user(user_id: GenericUUID, application: ApplicationDep):
    query = GetUserQuery(user_id=user_id)
    user = await application.execute_query(query)
    return UserResponse(
        **asdict(user),
        plants=[PlantInfo(**asdict(plant)) for plant in user.plants],
        roles=[RoleInfo(**asdict(role)) for role in user.roles],
    )


@router.get(
    "users/{user_id}/assignable_roles",
    summary="取得帳號可授權的角色",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[RoleInfo],
)
async def get_allowable_roles(user_id: GenericUUID, application: ApplicationDep):
    query = GetUserQuery(user_id=user_id)
    user = await application.execute_query(query)
    if not user.created_by_id:
        return []

    query = GetCreatedRolesQuery(user_id=user.created_by_id)
    created_roles = await application.execute_query(query)
    return [RoleInfo(**asdict(role)) for role in created_roles]


@router.post(
    "/users",
    summary="建立帳號",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_user"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_user(data: CreateUser, application: ApplicationDep):
    command = CreateUserCommand(
        account=data.account,
        name=data.name,
        email=data.email,
        password=data.password,
        tenant_id=data.tenant_id,
        role_ids=data.role_ids,
    )
    await application.execute_command(command)


@router.patch(
    "/users/{user_id}",
    summary="更新帳號",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_user"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_user(user_id: GenericUUID, data: UpdateUser, application: ApplicationDep):
    command = UpdateUserCommand(
        user_id=user_id,
        name=data.name,
        email=data.email,
        role_ids=data.role_ids,
    )
    await application.execute_command(command)


@router.patch(
    "/reset_password/{user_id}",
    summary="重設密碼",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["reset_password"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def reset_password(user_id: GenericUUID, data: ResetPassword, application: ApplicationDep):
    command = ResetPasswordCommand(user_id=user_id, new_password=data.password)
    await application.execute_command(command)


@router.delete(
    "/users/{user_id}",
    summary="刪除帳號",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_user"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(user_id: GenericUUID, application: ApplicationDep):
    command = DeleteUserCommand(user_id=user_id)
    await application.execute_command(command)
