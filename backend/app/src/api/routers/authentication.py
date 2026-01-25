from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Body, Depends, status, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm

from src.modules.authentication.application.commands import (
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
from src.modules.notification.application.commands import (
    ForgotTwoFactorCommand,
    SendEmailVerifyCommand,
)

from ..dependencies import ApplicationDep, NginxDep, authenticate
from ..schemas.authentication import LoginResponse, PermissionModuleItem, PlantInfo, UpdatePassword

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.post(
    "/send_email_verify",
    summary="發送信箱驗證信",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def send_email_verify(application: ApplicationDep, background_tasks: BackgroundTasks):
    background_tasks.add_task(application.execute, SendEmailVerifyCommand())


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
    await application.execute(command)


@router.post("/login", summary="登入", response_model=LoginResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], application: ApplicationDep
):
    query = LoginQuery(account=form_data.username, password=form_data.password)
    result = await application.execute(query)
    return result


@router.get(
    "/two_factor_qrcode",
    summary="兩階段驗證 QRCODE",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_class=FileResponse,
)
async def get_two_factor_qrcode(application: ApplicationDep):
    file_path = await application.execute(GetTwoFactorQRcodeQuery())
    return FileResponse(file_path)


@router.post(
    "/verify_two_factor",
    summary="兩階段驗證",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def verify_two_factor(
    code: Annotated[str, Body(embed=True, min_length=6, max_length=6)],
    ip: NginxDep,
    application: ApplicationDep,
):
    command = VerifyTwoFactorCommand(code=code, ip=ip)
    await application.execute(command)


@router.post(
    "/forgot_two_factor",
    summary="忘記兩階段驗證",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def forgot_two_factor(application: ApplicationDep, background_tasks: BackgroundTasks):
    background_tasks.add_task(application.execute, ForgotTwoFactorCommand())


@router.patch(
    "/update_password",
    summary="更新帳號密碼",
    dependencies=[Depends(authenticate(module_item=module_item))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_password(form_data: UpdatePassword, application: ApplicationDep):
    print(form_data)
    command = UpdatePasswordCommand(
        old_password=form_data.old_password, new_password=form_data.new_password
    )
    await application.execute(command)


@router.get(
    "/plants",
    summary="取得使用者案場資訊",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_model=list[PlantInfo],
)
async def get_plants(application: ApplicationDep):
    query = GetPlantsQuery()
    plants = await application.execute(query)
    return [PlantInfo(id=plant.id, name=plant.name) for plant in plants]


@router.get(
    "/permissions",
    summary="取得使用者權限",
    dependencies=[Depends(authenticate(module_item=module_item))],
    response_model=list[PermissionModuleItem],
)
async def get_permissions(application: ApplicationDep):
    query = GetPermissionsQuery()
    permissions = await application.execute(query)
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
