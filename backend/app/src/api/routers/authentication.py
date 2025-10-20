from pathlib import Path
from typing import Annotated
from dataclasses import asdict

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
    GetTwoFactorQRcodeQuery,
    GetPermissionsQuery,
    LoginQuery,
)
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.modules.authentication.dependency import LoginDep, UpdatePasswordDep

from ..dependencies import NginxDep
from ..schemas.authentication import LoginResponse, PermissionModuleItem, PlantInfo, UpdatePassword

router = APIRouter(
    prefix=f"/{Path(__file__).stem}",
    tags=[Path(__file__).stem],
    responses={404: {"description": "NotFound"}},
)


@router.post("/login", summary="登入", response_model=LoginResponse)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], handler: LoginDep):
    query = LoginQuery(account=form_data.username, password=form_data.password)
    result = await handler(query)
    return result


@router.patch("/update_password", summary="更新帳號密碼", status_code=status.HTTP_204_NO_CONTENT)
async def update_password(form_data: UpdatePassword, handler: UpdatePasswordDep):
    command = UpdatePasswordCommand(
        old_password=form_data.old_password, new_password=form_data.new_password
    )
    await handler(command)


@router.post("/two_factor", summary="兩階段驗證", status_code=status.HTTP_204_NO_CONTENT)
async def verify_two_factor(
    code: Annotated[str, Body(embed=True, min_length=6, max_length=6)],
    ip: NginxDep,
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = VerifyTwoFactorCommand(code=code, ip=str(ip), current_user_id=current_user_id)
    await application.execute_command(command)


@router.get("/two_factor", summary="兩階段驗證 QRCODE", response_class=FileResponse)
async def get_two_factor_qrcode(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetTwoFactorQRcodeQuery(current_user_id=current_user_id)
    file_path = await application.execute_query(query)
    return FileResponse(file_path)


@router.post("/forgot_two_factor", summary="忘記兩階段驗證", status_code=status.HTTP_204_NO_CONTENT)
async def forgot_two_factor(application: ApplicationDep, current_user_id: CurrentUserDep):
    command = ForgotTwoFactorCommand(current_user_id=current_user_id)
    await application.execute_command(command)


@router.post("/send_email_verify", summary="發送信箱驗證信", status_code=status.HTTP_204_NO_CONTENT)
async def send_email_verify(application: ApplicationDep, current_user_id: CurrentUserDep):
    command = SendEmailVerifyCommand(current_user_id=current_user_id)
    await application.execute_command(command)


@router.post("/verify_email", summary="信箱驗證", status_code=status.HTTP_204_NO_CONTENT)
async def verify_email(
    code: Annotated[str, Body(embed=True, min_length=6, max_length=6)],
    application: ApplicationDep,
    current_user_id: CurrentUserDep,
):
    command = VerifyEmailCommand(code=code, current_user_id=current_user_id)
    await application.execute_command(command)


@router.get("/plants", summary="取得使用者案場資訊", response_model=list[PlantInfo])
async def get_user_plants(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetPlantsQuery(current_user_id=current_user_id)
    plants = await application.execute_query(query)
    return [PlantInfo(**asdict(plant)) for plant in plants]


@router.get("/permissions", summary="取得使用者權限", response_model=list[PermissionModuleItem])
async def get_user_permissions(application: ApplicationDep, current_user_id: CurrentUserDep):
    query = GetPermissionsQuery(current_user_id=current_user_id)
    permissions = await application.execute_query(query)
    return [
        PermissionModuleItem(
            operation_en_name=permission.operation_en_name,
            operation_zh_name=permission.operation_zh_name,
            module_item_en_name=permission.module_item_en_name,
            module_item_zh_name=permission.module_item_zh_name,
            module_en_name=permission.module_en_name,
            module_zh_name=permission.module_zh_name,
        )
        for permission in permissions
    ]
