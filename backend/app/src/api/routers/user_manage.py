from pathlib import Path
from uuid import UUID
from dataclasses import asdict

from fastapi import APIRouter, Depends, status

from ..dependencies import CurrentUserDep, PaginationQueryDep, authenticate, ApplicationDep
from src.modules.authentication.application.commands import (
    CreateUserCommand,
    UpdateUserCommand,
    ResetPasswordCommand,
    DeleteUserCommand,
)
from ..schemas.paginate import PaginationResponse
from ..schemas.user_manage import (
    CreateUser,
    PlantInfo,
    ResetPassword,
    RoleInfo,
    UpdateUser,
    UserInfo,
    UserResponse,
)
from src.modules.authentication.application.queries import (
    GetUserDescendantsQuery,
    GetUserQuery,
    GetCreatedRolesQuery,
)

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/users",
    summary="取得全部帳號資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[UserInfo],
)
async def get_all_users(
    application: ApplicationDep, pagination: PaginationQueryDep, current_user_id: CurrentUserDep
):
    query = GetUserDescendantsQuery(current_user_id=current_user_id)
    total, users = await application.execute_query(query, pagination)
    return PaginationResponse[UserInfo](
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
async def get_single_user(
    user_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep
):
    query = GetUserQuery(user_id=user_id, current_user_id=current_user_id)
    user = await application.execute_query(query)
    return UserResponse(
        **asdict(user),
        plants=[PlantInfo(**asdict(plant)) for plant in user.plants],
        roles=[RoleInfo(**asdict(role)) for role in user.roles],
    )


@router.get(
    "users/{user_id}/roles",
    summary="取得帳號可授權的角色",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[RoleInfo],
)
async def get_creator_roles(
    user_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep
):
    query = GetUserQuery(user_id=user_id, current_user_id=current_user_id)
    user = await application.execute_query(query)
    query = GetCreatedRolesQuery(current_user_id=user.created_by_id)
    roles = await application.execute_query(query)
    return [RoleInfo(**asdict(role)) for role in roles]


@router.post(
    "/users",
    summary="建立帳號",
    dependencies=[Depends(authenticate(permissions=["create_user"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    data: CreateUser, application: ApplicationDep, current_user_id: CurrentUserDep
):
    command = CreateUserCommand(
        account=data.account,
        name=data.name,
        email=data.email,
        password=data.password,
        tenant_id=data.tenant_id,
        role_ids=data.role_ids,
        current_user_id=current_user_id,
    )
    await application.execute_command(command)


@router.patch(
    "/users/{user_id}",
    summary="更新帳號",
    dependencies=[Depends(authenticate(permissions=["update_user"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_user(
    user_id: UUID,
    data: UpdateUser,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = UpdateUserCommand(
        user_id=user_id,
        name=data.name,
        email=data.email,
        role_ids=data.role_ids,
        current_user_id=current_user_id,
    )
    await application.execute_command(command)


@router.patch(
    "/reset_password/{user_id}",
    summary="重設密碼",
    dependencies=[Depends(authenticate(permissions=["reset_password"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def reset_password(
    user_id: UUID,
    data: ResetPassword,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = ResetPasswordCommand(
        user_id=user_id,
        new_password=data.password,
        current_user_id=current_user_id,
    )
    await application.execute_command(command)


@router.delete(
    "/users/{user_id}",
    summary="刪除帳號",
    dependencies=[Depends(authenticate(permissions=["delete_user"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(user_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep):
    command = DeleteUserCommand(user_id=user_id, current_user_id=current_user_id)
    await application.execute_command(command)
