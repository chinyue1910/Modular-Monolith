import os
import re
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, cast

from fastapi import (
    APIRouter,
    Body,
    Depends,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from linebot.v3.exceptions import InvalidSignatureError  # pyright: ignore[reportMissingTypeStubs]
from linebot.v3.messaging.models import (  # pyright: ignore[reportMissingTypeStubs]
    PostbackAction,
    RichMenuArea,
    RichMenuBounds,
    RichMenuRequest,
    RichMenuSize,
)
from linebot.v3.webhook import WebhookParser, WebhookPayload  # pyright: ignore[reportMissingTypeStubs]
from linebot.v3.webhooks.models import Event  # pyright: ignore[reportMissingTypeStubs]

from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.modules.shared.domain.value_objects import FileObject
from src.modules.notification.application.commands import (
    CreateLineBotCommand,
    CreateRichMenuCommand,
    DeleteLineBotCommand,
    UpdateLineBotCommand,
    UpdateLineBotPlantsCommand,
    UpdateRichMenuCommand,
    UploadRichMenuImageCommand,
)
from src.modules.notification.application.queries import (
    GetLineBotByChannelQuery,
    GetLineBotQuery,
    GetLineBotsQuery,
    GetRichMenuImageQuery,
    LoginWithNonceQuery,
)
from src.modules.notification.domain.value_object import Action
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import (
    ApplicationDep,
    LineBotWebhookProcessorDep,
    PaginationQueryDep,
    authenticate,
)
from ..schemas.line_bot_setting import (
    CreateLineBot,
    LineBotInfo,
    LineBotResponse,
    PlantInfo,
    PostBackData,
    SetRichMenuType,
    UpdateLineBot,
)
from ..schemas.paginate import PaginationResponse

templates = Jinja2Templates(directory=f"{os.getcwd()}/app/src/templates")

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get("/", summary="LINE 帳號綁定頁面", response_class=HTMLResponse)
async def line_account_link_page(
    request: Request, link_token: Annotated[str, Query(alias="linkToken")]
):
    return templates.TemplateResponse(
        request=request,
        name="account_link.html",
        context={
            "link_token": link_token,
        },
    )


@router.get(
    "/line_bots",
    summary="取得全部 LINE Bot 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[LineBotInfo],
)
async def get_all_line_bots(application: ApplicationDep, pagination: PaginationQueryDep):
    query = GetLineBotsQuery()
    total, line_bots = await application.execute_query(query, pagination)
    return PaginationResponse[LineBotInfo](
        **asdict(pagination),
        total=total,
        items=[
            LineBotInfo(**asdict(line_bot), plant_names=[plant.name for plant in line_bot.plants])
            for line_bot in line_bots
        ],
    )


@router.get(
    "/line_bots/{line_bot_id}",
    summary="取得指定 LINE Bot 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=LineBotResponse,
)
async def get_single_line_bot(line_bot_id: GenericUUID, application: ApplicationDep):
    query = GetLineBotQuery(line_bot_id=line_bot_id)
    line_bot = await application.execute_query(query)
    return LineBotResponse(
        **asdict(line_bot), plant_names=[plant.name for plant in line_bot.plants]
    )


@router.get(
    "/plants",
    summary="取得使用者可管理的 Plant 列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[PlantInfo],
)
async def get_user_plants(application: ApplicationDep):
    query = GetPlantsQuery()
    plants = await application.execute_query(query)
    return [PlantInfo(**asdict(plant)) for plant in plants]


@router.post(
    "/line_bots",
    summary="新增 LINE Bot",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_line_bot"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_line_bot(data: CreateLineBot, application: ApplicationDep):
    command = CreateLineBotCommand(**data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/line_bots/{line_bot_id}",
    summary="更新 LINE Bot",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_line_bot(
    line_bot_id: GenericUUID, data: UpdateLineBot, application: ApplicationDep
):
    command = UpdateLineBotCommand(line_bot_id=line_bot_id, **data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/line_bots/{line_bot_id}/plants",
    summary="更新 LINE Bot 所管理的 Plant 列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_line_bot_plants(
    line_bot_id: GenericUUID,
    plant_ids: Annotated[list[GenericUUID], Body(embed=True, alias="plant_ids")],
    application: ApplicationDep,
):
    command = UpdateLineBotPlantsCommand(line_bot_id=line_bot_id, plant_ids=plant_ids)
    await application.execute_command(command)


@router.post(
    "/line_bots/{line_bot_id}/rich_menus",
    summary="建立 LINE Bot Rich Menu",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
)
async def create_line_bot_rich_menu(
    line_bot_id: GenericUUID,
    data: Annotated[
        str,
        Body(
            openapi_examples={
                "預設選單": {
                    "summary": "預設選單",
                    "description": "預設選單包含使用說明和會員綁定功能",
                    "value": RichMenuRequest(
                        name="預設選單",
                        size=RichMenuSize(width=2500, height=1686),
                        chatBarText="查看更多資訊",
                        selected=True,
                        areas=[
                            RichMenuArea(
                                bounds=RichMenuBounds(x=204, y=979, width=839, height=657),
                                action=PostbackAction(
                                    label=Action.Introduction.value,
                                    data=PostBackData(action=Action.Introduction).model_dump_json(),
                                    displayText="使用說明",
                                    inputOption=None,
                                    fillInText="使用說明",
                                ),
                            ),
                            RichMenuArea(
                                bounds=RichMenuBounds(x=1453, y=979, width=839, height=661),
                                action=PostbackAction(
                                    label=Action.MemberBinding.value,
                                    data=PostBackData(
                                        action=Action.MemberBinding
                                    ).model_dump_json(),
                                    displayText="會員綁定",
                                    inputOption=None,
                                    fillInText="會員綁定",
                                ),
                            ),
                        ],
                    ).to_json(),
                },
                "功能選單": {
                    "summary": "功能選單",
                    "description": "功能選單包含維護總覽、今日工單、今日告警、今日用電和今日發電功能",
                    "value": RichMenuRequest(
                        name="功能選單",
                        size=RichMenuSize(width=2500, height=1686),
                        chatBarText="查看更多資訊",
                        selected=True,
                        areas=[
                            RichMenuArea(
                                bounds=RichMenuBounds(x=72, y=174, width=699, height=686),
                                action=PostbackAction(
                                    label=Action.MaintenanceOverview.value,
                                    data=PostBackData(
                                        action=Action.MaintenanceOverview
                                    ).model_dump_json(),
                                    displayText="維護總覽",
                                    inputOption=None,
                                    fillInText="維護總覽",
                                ),
                            ),
                            RichMenuArea(
                                bounds=RichMenuBounds(x=1733, y=174, width=695, height=688),
                                action=PostbackAction(
                                    label=Action.PowerConsumption.value,
                                    data=PostBackData(
                                        action=Action.PowerConsumption
                                    ).model_dump_json(),
                                    displayText="今日用電",
                                    inputOption=None,
                                    fillInText="今日用電",
                                ),
                            ),
                            RichMenuArea(
                                bounds=RichMenuBounds(x=199, y=919, width=686, height=691),
                                action=PostbackAction(
                                    label=Action.WorkOrderList.value,
                                    data=PostBackData(
                                        action=Action.WorkOrderList
                                    ).model_dump_json(),
                                    displayText="今日工單",
                                    inputOption=None,
                                    fillInText="今日工單",
                                ),
                            ),
                            RichMenuArea(
                                bounds=RichMenuBounds(x=1619, y=907, width=686, height=695),
                                action=PostbackAction(
                                    label=Action.AlarmList.value,
                                    data=PostBackData(action=Action.AlarmList).model_dump_json(),
                                    displayText="今日告警",
                                    inputOption=None,
                                    fillInText="今日告警",
                                ),
                            ),
                            RichMenuArea(
                                bounds=RichMenuBounds(x=975, y=1000, width=546, height=555),
                                action=PostbackAction(
                                    label=Action.Introduction.value,
                                    data=PostBackData(action=Action.Introduction).model_dump_json(),
                                    displayText="使用說明",
                                    inputOption=None,
                                    fillInText="使用說明",
                                ),
                            ),
                        ],
                    ).to_json(),
                },
            }
        ),
    ],
    application: ApplicationDep,
):
    command = CreateRichMenuCommand(line_bot_id=line_bot_id, rich_menu_setting=data)
    await application.execute_command(command)


@router.patch(
    "/line_bots/{line_bot_id}/rich_menus/{rich_menu_id}",
    summary="設定 LINE Bot Rich Menu 狀態",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_line_bot_rich_menu(
    line_bot_id: GenericUUID,
    rich_menu_id: GenericUUID,
    data: SetRichMenuType,
    application: ApplicationDep,
):
    command = UpdateRichMenuCommand(
        line_bot_id=line_bot_id, rich_menu_id=rich_menu_id, rich_menu_type=data.rich_menu_type
    )
    await application.execute_command(command)


@router.post(
    "/line_bots/{line_bot_id}/rich_menus/{rich_menu_id}/thumbnail",
    summary="上傳 LINE Bot Rich Menu 縮圖",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def upload_line_bot_rich_menu_image(
    line_bot_id: GenericUUID,
    rich_menu_id: GenericUUID,
    rich_menu_image: UploadFile,
    application: ApplicationDep,
):
    if not rich_menu_image.content_type or not bool(
        re.match(r"^image\/\w+$", rich_menu_image.content_type)
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="無效的圖片格式")

    command = UploadRichMenuImageCommand(
        line_bot_id=line_bot_id,
        rich_menu_id=rich_menu_id,
        rich_menu_image=FileObject(
            filename=rich_menu_image.filename or "",
            stream=rich_menu_image.file,
            size=rich_menu_image.size or 0,
            content_type=rich_menu_image.content_type,
        ),
    )
    await application.execute_command(command)


@router.get(
    "/line_bots/{line_bot_id}/rich_menu/{rich_menu_id}/thumbnail",
    summary="取得 LINE Bot Rich Menu 縮圖",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_line_bot_rich_menu_image(
    line_bot_id: GenericUUID, rich_menu_id: GenericUUID, application: ApplicationDep
):
    query = GetRichMenuImageQuery(line_bot_id=line_bot_id, rich_menu_id=rich_menu_id)
    image_stream = await application.execute_query(query)
    return StreamingResponse(
        content=image_stream.stream,
        media_type=image_stream.content_type,
        headers={"Content-Disposition": f'attachment; filename="{image_stream.filename}"'},
    )


@router.delete(
    "/line_bots/{line_bot_id}",
    summary="刪除 LINE Bot",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_line_bot(line_bot_id: GenericUUID, application: ApplicationDep):
    command = DeleteLineBotCommand(line_bot_id=line_bot_id)
    await application.execute_command(command)


@router.post("/link", summary="LINE 帳號綁定")
async def link_line_account(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    application: ApplicationDep,
    link_token: Annotated[str, Query(alias="linkToken")],
):
    query = LoginWithNonceQuery(account=form_data.username, password=form_data.password)
    nonce = await application.execute_query(query)
    return RedirectResponse(
        url=f"https://access.line.me/dialog/bot/accountLink?linkToken={link_token}&nonce={nonce}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/{channel_id}/callback", summary="LINE Bot Callback")
async def line_bot_callback(
    x_line_signature: Annotated[str, Header()],
    channel_id: str,
    application: ApplicationDep,
    line_webhook_processor: LineBotWebhookProcessorDep,
    request: Request,
):
    try:
        query = GetLineBotByChannelQuery(channel_id=channel_id)
        line_bot = await application.execute_query(query)
        events: WebhookPayload | list[Event] = WebhookParser(  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            channel_secret=line_bot.channel_secret
        ).parse((await request.body()).decode(), x_line_signature)
        await line_webhook_processor.process_webhook_events(
            channel_id, events if isinstance(events, list) else cast(list[Event], events.events)
        )
    except InvalidSignatureError as ex:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ex.message)

    return "OK"
