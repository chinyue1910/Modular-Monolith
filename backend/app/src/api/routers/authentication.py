from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Body, Depends, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm

from src.modules.authentication.application.commands import (
    ForgotTwoFactorCommand,
    SendEmailVerifyCommand,
    UpdatePasswordCommand,
    VerifyEmailCommand,
    VerifyTwoFactorCommand,
)
from src.modules.authentication.application.queries import (
    GetPermissionsQuery,
    GetTwoFactorQRcodeQuery,
    LoginQuery,
)
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, NginxDep, authenticate
from ..schemas.authentication import LoginResponse, PermissionModuleItem, PlantInfo, UpdatePassword

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.post("/login", summary="登入", response_model=LoginResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], application: ApplicationDep
):
    query = LoginQuery(account=form_data.username, password=form_data.password)
    result = await application.execute_query(query)
    return result


@router.patch(
    "/update_password",
    summary="更新帳號密碼",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_password(form_data: UpdatePassword, application: ApplicationDep):
    command = UpdatePasswordCommand(
        old_password=form_data.old_password, new_password=form_data.new_password
    )
    await application.execute_command(command)


@router.post(
    "/two_factor",
    summary="兩階段驗證",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def verify_two_factor(
    code: Annotated[str, Body(embed=True, min_length=6, max_length=6)],
    ip: NginxDep,
    application: ApplicationDep,
):
    command = VerifyTwoFactorCommand(code=code, ip=str(ip))
    await application.execute_command(command)


@router.get(
    "/two_factor",
    summary="兩階段驗證 QRCODE",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_class=FileResponse,
)
async def get_two_factor_qrcode(application: ApplicationDep):
    file_path = await application.execute_query(GetTwoFactorQRcodeQuery())
    return FileResponse(file_path)


@router.post(
    "/forgot_two_factor",
    summary="忘記兩階段驗證",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def forgot_two_factor(application: ApplicationDep):
    await application.execute_command(ForgotTwoFactorCommand())


@router.post(
    "/send_email_verify",
    summary="發送信箱驗證信",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def send_email_verify(application: ApplicationDep):
    await application.execute_command(SendEmailVerifyCommand())


@router.post(
    "/verify_email",
    summary="信箱驗證",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def verify_email(
    code: Annotated[str, Body(embed=True, min_length=6, max_length=6)], application: ApplicationDep
):
    command = VerifyEmailCommand(code=code)
    await application.execute_command(command)


@router.get(
    "/users/{user_id}/plants",
    summary="取得使用者案場資訊",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_model=list[PlantInfo],
)
async def get_user_plants(application: ApplicationDep, user_id: GenericUUID):
    query = GetPlantsQuery(user_id=user_id)
    plants = await application.execute_query(query)
    return [PlantInfo(**asdict(plant)) for plant in plants]


@router.get(
    "/users/{user_id}/permissions",
    summary="取得使用者權限",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_model=list[PermissionModuleItem],
)
async def get_user_permissions(application: ApplicationDep, user_id: GenericUUID):
    query = GetPermissionsQuery(user_id=user_id)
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
