from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.notification.application.commands import (
    UpdateLineAccountCommand,
    AccountUnlinkCommand,
)
from src.modules.notification.application.queries import (
    GetLineBotsQuery,
    GetLineAccountsQuery,
    GetLineAccountQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.line_user_manage import LineBotInfo, LineAccountInfo, UpdateLineAccount
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/line_bots",
    summary="取得全部 LINE Bot 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[LineBotInfo],
)
async def get_all_line_bots(application: ApplicationDep):
    query = GetLineBotsQuery()
    line_bots = await application.execute_query(query)
    return [LineBotInfo(**asdict(line_bot)) for line_bot in line_bots]


@router.get(
    "/line_bots/{line_bot_id}/line_accounts",
    summary="取得指定 LINE Bot 底下的全部 LINE 帳號",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[LineAccountInfo],
)
async def get_line_accounts_by_line_bot(
    line_bot_id: GenericUUID,
    pagination: PaginationQueryDep,
    application: ApplicationDep,
):
    query = GetLineAccountsQuery(line_bot_id=line_bot_id)
    total, line_accounts = await application.execute_query(query, pagination=pagination)
    return PaginationResponse[LineAccountInfo](
        **asdict(pagination),
        total=total,
        items=[
            LineAccountInfo(
                id=line_account.id,
                line_user_id=line_account.line_id,
                name=line_account.name,
                active=line_account.active,
                remark=line_account.remark,
            )
            for line_account in line_accounts
        ],
    )


@router.get(
    "/line_bots/{line_bot_id}/line_accounts/{line_account_id}",
    summary="取得指定 LINE 帳號資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=LineAccountInfo,
)
async def get_line_account(
    line_bot_id: GenericUUID, line_account_id: GenericUUID, application: ApplicationDep
):
    query = GetLineAccountQuery(line_bot_id=line_bot_id, line_account_id=line_account_id)
    line_account = await application.execute_query(query)
    return LineAccountInfo(
        id=line_account.id,
        line_user_id=line_account.line_id,
        name=line_account.name,
        active=line_account.active,
        remark=line_account.remark,
    )


@router.patch(
    "/line_bots/{line_bot_id}/line_accounts/{line_account_id}",
    summary="更新指定 LINE 帳號資訊",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_line_account"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_line_account(
    line_bot_id: GenericUUID,
    line_account_id: GenericUUID,
    data: UpdateLineAccount,
    application: ApplicationDep,
):
    command = UpdateLineAccountCommand(
        line_bot_id=line_bot_id,
        line_account_id=line_account_id,
        active=data.active,
        remark=data.remark,
    )
    await application.execute_command(command)


@router.delete(
    "/line_bots/{line_bot_id}/line_accounts/{line_account_id}",
    summary="解除綁定指定 LINE 帳號",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["delete_line_account"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_line_account(
    line_bot_id: GenericUUID, line_account_id: GenericUUID, application: ApplicationDep
):
    command = AccountUnlinkCommand(line_bot_id=line_bot_id, line_account_id=line_account_id)
    await application.execute_command(command)
