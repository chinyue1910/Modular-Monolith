from pathlib import Path
from uuid import UUID
from dataclasses import asdict

from fastapi import APIRouter, Depends, status

from src.modules.authentication.application.queries import (
    GetCreatedRolesQuery,
    GetDocumentsQuery,
    GetPermissionsQuery,
    GetPlantsQuery,
    GetRoleQuery,
    GetScadasQuery,
)

from src.modules.authentication.application.commands import (
    CreateRoleCommand,
    UpdateRoleCommand,
    DeleteRoleCommand,
)

from ..dependencies import ApplicationDep, CurrentUserDep, PaginationQueryDep, authenticate
from ..schemas.data_export import DocumentInfo
from ..schemas.paginate import PaginationResponse
from ..schemas.role_setting import (
    CreateRole,
    PermissionModuleItem,
    RoleInfo,
    RoleResponse,
    RoleScadaPermissionInfo,
    UpdateRole,
)
from ..schemas.system_setting import PlantInfo

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/roles",
    summary="取得所有角色資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[RoleInfo],
)
async def get_all_roles(
    application: ApplicationDep, pagination: PaginationQueryDep, current_user_id: CurrentUserDep
):
    query = GetCreatedRolesQuery(current_user_id=current_user_id)
    total, roles = await application.execute_query(query, pagination)
    return PaginationResponse[RoleInfo](
        total=total,
        items=[RoleInfo(**asdict(role)) for role in roles],
    )


@router.get(
    "/roles/{role_id}",
    summary="取得角色資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=RoleResponse,
)
async def get_single_role(
    role_id: UUID, application: ApplicationDep, current_user_id: CurrentUserDep
):
    query = GetRoleQuery(role_id=role_id, current_user_id=current_user_id)
    role = await application.execute_query(query)
    return RoleResponse(
        **asdict(role),
        permissions=[
            PermissionModuleItem(
                operation_en_name=permission.operation_en_name,
                operation_zh_name=permission.operation_zh_name,
                item_en_name=permission.module_item_en_name,
                item_zh_name=permission.module_item_zh_name,
                module_en_name=permission.module_en_name,
                module_zh_name=permission.module_zh_name,
            )
            for permission in role.permissions
        ],
        plants=[PlantInfo(**asdict(plant)) for plant in role.plants],
        documents=[DocumentInfo(**asdict(document)) for document in role.documents],
        scadas=[RoleScadaPermissionInfo(**asdict(scada)) for scada in role.scadas],
    )


@router.get(
    "/plants",
    summary="取得角色可授權的案場資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[PlantInfo],
)
async def get_plants(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetPlantsQuery(current_user_id=current_user_id)
    plants = await application.execute_query(query)
    return [PlantInfo(**asdict(plant)) for plant in plants]


@router.get(
    "/permissions",
    summary="取得角色可授權的權限資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[PermissionModuleItem],
)
async def get_permissions(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetPermissionsQuery(current_user_id=current_user_id)
    permissions = await application.execute_query(query)
    return [
        PermissionModuleItem(
            operation_en=permission.operation_en_name,
            operation_zh=permission.operation_zh_name,
            item_en_name=permission.module_item_en_name,
            item_zh_name=permission.module_item_zh_name,
            module_en_name=permission.module_en_name,
            module_zh_name=permission.module_zh_name,
        )
        for permission in permissions
    ]


@router.get(
    "/documents",
    summary="取得角色可授權的文件資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DocumentInfo],
)
async def get_role_documents(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetDocumentsQuery(current_user_id=current_user_id)
    documents = await application.execute_query(query)
    return [DocumentInfo(**asdict(document)) for document in documents]


@router.get(
    "/scadas",
    summary="取得角色可授權的SCADA資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[RoleScadaPermissionInfo],
)
async def get_role_scadas(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetScadasQuery(current_user_id=current_user_id)
    scadas = await application.execute_query(query)
    return [
        RoleScadaPermissionInfo(
            id=scada.id,
            name=scada.name,
            local=scada.local,
            remote=scada.remote,
        )
        for scada in scadas
    ]


@router.post(
    "/roles",
    summary="建立角色",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_role"]))],
    status_code=status.HTTP_201_CREATED,
    response_model=RoleResponse,
)
async def create_role(
    data: CreateRole, application: ApplicationDep, current_user_id: CurrentUserDep
):
    command = CreateRoleCommand(
        name=data.name,
        active=data.active,
        permissions=data.permissions,
        plants=data.plants,
        documents=data.documents,
        scadas=data.scadas,
        current_user_id=current_user_id,
    )
    await application.execute_command(command, current_user_id=current_user_id)


@router.patch(
    "/roles/{role_id}",
    summary="更新角色",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_role"]))],
    response_model=RoleResponse,
)
async def update_role(
    role_id: UUID,
    data: UpdateRole,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = UpdateRoleCommand(
        role_id=role_id,
        name=data.name,
        active=data.active,
        permissions=data.permissions,
        plants=data.plants,
        documents=data.documents,
        scadas=data.scadas,
        current_user_id=current_user_id,
    )
    await application.execute_command(command, current_user_id=current_user_id)


@router.delete(
    "/roles/{role_id}",
    summary="刪除角色",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_role"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_role(
    role_id: UUID,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = DeleteRoleCommand(role_id=role_id, current_user_id=current_user_id)
    await application.execute_command(command, current_user_id=current_user_id)
