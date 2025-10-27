from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, status, Body
from fastapi.responses import StreamingResponse
from src.dependency import CurrentUserDep, authenticate
from src.schema.line_bot_setting import (
    CreateLineBot,
    CreateRichMenu,
    LineBotInfo,
    LineBotResponse,
    RichMenuInfo,
    UpdateLineBot,
)
from src.service import LineBotSettingServiceDep, PlantSettingServiceDep
from src.schema.line import Action, PostBackData
from src.model.rich_menu import RichMenuType
from linebot.v3.messaging.models import (
    PostbackAction,
    RichMenuArea,
    RichMenuBounds,
    RichMenuRequest,
    RichMenuSize,
)

router = APIRouter(
    prefix=f"/{Path(__file__).stem}",
    tags=[Path(__file__).stem],
    responses={404: {"description": "NotFound"}},
)


@router.get(
    "/line_bots",
    summary="取得全部 LINE Bot 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[LineBotInfo],
)
async def get_all_line_bots(
    line_bot_setting_service: LineBotSettingServiceDep, current_user: CurrentUserDep
):
    line_bots = await line_bot_setting_service.get_all_line_bots(current_user=current_user)
    return [LineBotInfo.from_orm(line_bot) for line_bot in line_bots]


@router.get(
    "/line_bots/{line_bot_id}",
    summary="取得指定 LINE Bot 資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=LineBotResponse,
)
async def get_single_line_bot(
    line_bot_id: int,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    line_bot = await line_bot_setting_service.access_check(
        line_bot_id=line_bot_id, current_user=current_user
    )
    return LineBotResponse.from_orm(line_bot)


@router.get(
    "/line_bots/{line_bot_id}/rich_menu/{rich_menu_id}/thumbnail",
    summary="取得 LINE Bot Rich Menu 縮圖",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_line_bot_rich_menu_image(
    line_bot_id: int,
    rich_menu_id: int,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    return await line_bot_setting_service.get_line_bot_rich_menu_image(
        line_bot_id=line_bot_id, rich_menu_id=rich_menu_id, current_user=current_user
    )


@router.post(
    "/line_bots",
    summary="新增 LINE Bot",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_line_bot"]))],
    response_model=LineBotResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_line_bot(
    data: CreateLineBot,
    plant_setting_service: PlantSettingServiceDep,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    for plant_id in data.plant_ids:
        await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    line_bot = await line_bot_setting_service.create_line_bot(data=data)
    return LineBotResponse.from_orm(line_bot)


@router.patch(
    "/line_bots/{line_bot_id}/plants",
    summary="更新 LINE Bot 所屬 Plant",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    response_model=LineBotResponse,
)
async def update_line_bot(
    line_bot_id: int,
    data: UpdateLineBot,
    plant_setting_service: PlantSettingServiceDep,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    for plant_id in data.plant_ids:
        await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    line_bot = await line_bot_setting_service.update_line_bot(
        line_bot_id=line_bot_id, data=data, current_user=current_user
    )
    return LineBotResponse.from_orm(line_bot)


@router.post(
    "/line_bots/{line_bot_id}/rich_menu",
    summary="建立 LINE Bot Rich Menu",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    response_model=RichMenuInfo,
)
async def create_line_bot_rich_menu(
    line_bot_id: int,
    data: Annotated[
        CreateRichMenu,
        Body(
            openapi_examples={
                "預設選單": {
                    "summary": "預設選單",
                    "description": "預設選單包含使用說明和會員綁定功能",
                    "value": {
                        "rich_menu_type": RichMenuType.DEFAULT,
                        "rich_menu_setting": RichMenuRequest(
                            name="預設選單",
                            size=RichMenuSize(width=2500, height=1686),
                            chatBarText="查看更多資訊",
                            selected=True,
                            areas=[
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=204, y=979, width=839, height=657),
                                    action=PostbackAction(
                                        label=Action.Introduction.value,
                                        data=PostBackData(
                                            action=Action.Introduction
                                        ).model_dump_json(),
                                    ),
                                ),
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=1453, y=979, width=839, height=661),
                                    action=PostbackAction(
                                        label=Action.MemberBinding.value,
                                        data=PostBackData(
                                            action=Action.MemberBinding
                                        ).model_dump_json(),
                                    ),
                                ),
                            ],
                        ).to_json(),
                    },
                },
                "功能選單": {
                    "summary": "功能選單",
                    "description": "功能選單包含維護總覽、今日工單、今日告警、今日用電和今日發電功能",
                    "value": {
                        "rich_menu_type": RichMenuType.MEMBER,
                        "rich_menu_setting": RichMenuRequest(
                            name="功能選單",
                            size=RichMenuSize(width=2500, height=1686),
                            chatBarText="查看更多資訊",
                            selected=True,
                            areas=[
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=72, y=174, width=699, height=686),
                                    action=PostbackAction(
                                        label=Action.MaintainOverview.value,
                                        data=PostBackData(
                                            action=Action.MaintainOverview
                                        ).model_dump_json(),
                                    ),
                                ),
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=1733, y=174, width=695, height=688),
                                    action=PostbackAction(
                                        label=Action.PowerConsumption.value,
                                        data=PostBackData(
                                            action=Action.PowerConsumption
                                        ).model_dump_json(),
                                    ),
                                ),
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=199, y=919, width=686, height=691),
                                    action=PostbackAction(
                                        label=Action.WorkOrderList.value,
                                        data=PostBackData(
                                            action=Action.WorkOrderList
                                        ).model_dump_json(),
                                    ),
                                ),
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=1619, y=907, width=686, height=695),
                                    action=PostbackAction(
                                        label=Action.AlarmList.value,
                                        data=PostBackData(
                                            action=Action.AlarmList
                                        ).model_dump_json(),
                                    ),
                                ),
                                RichMenuArea(
                                    bounds=RichMenuBounds(x=975, y=1000, width=546, height=555),
                                    action=PostbackAction(
                                        label=Action.Introduction.value,
                                        data=PostBackData(
                                            action=Action.Introduction
                                        ).model_dump_json(),
                                    ),
                                ),
                            ],
                        ).to_json(),
                    },
                },
            }
        ),
    ],
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    rich_menu = await line_bot_setting_service.create_line_bot_rich_menu(
        line_bot_id=line_bot_id, data=data, current_user=current_user
    )
    return rich_menu


@router.post(
    "/line_bots/{line_bot_id}/rich_menu/{rich_menu_id}/thumbnail",
    summary="上傳 LINE Bot Rich Menu 縮圖",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def upload_line_bot_rich_menu_image(
    line_bot_id: int,
    rich_menu_id: int,
    rich_menu_image: UploadFile,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    await line_bot_setting_service.upload_line_bot_rich_menu_image(
        line_bot_id=line_bot_id,
        rich_menu_id=rich_menu_id,
        rich_menu_image=rich_menu_image,
        current_user=current_user,
    )


@router.delete(
    "/line_bots/{line_bot_id}",
    summary="刪除 LINE Bot",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_line_bot"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_line_bot(
    line_bot_id: int,
    line_bot_setting_service: LineBotSettingServiceDep,
    current_user: CurrentUserDep,
):
    await line_bot_setting_service.delete_line_bot(
        line_bot_id=line_bot_id, current_user=current_user
    )
