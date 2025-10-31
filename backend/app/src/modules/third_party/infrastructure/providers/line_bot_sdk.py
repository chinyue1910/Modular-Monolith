from typing import BinaryIO
from linebot.v3.messaging import ApiClient, Configuration, MessagingApi, MessagingApiBlob
from linebot.v3.messaging.exceptions import ApiException
from fastapi import HTTPException
from linebot.v3.messaging.models import (
    RichMenuRequest,
    RichMenuArea,
    RichMenuBounds,
    RichMenuSize,
)

from ...application.providers import LineBotAPIProvider


class LineBotSDKProvider(LineBotAPIProvider):
    def __init__(self) -> None:
    
    async def create_rich_menu(self, line_bot, rich_menu_type, rich_menu_setting) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                rich_menu_request = RichMenuRequest.from_json(rich_menu_setting)
                messaging_api.validate_rich_menu_object(rich_menu_request=rich_menu_request)
                response = messaging_api.create_rich_menu(rich_menu_request=rich_menu_request)
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"Rich Menu 建立錯誤: {ex.reason}"
                )

    async def upload_rich_menu_image(self, line_bot, rich_menu_id, rich_menu_image) -> None:
        # Implementation using LINE Bot SDK to upload a rich menu image
        pass

    async def get_rich_menu_image(self, line_bot, rich_menu_id) -> BinaryIO:
        # Implementation using LINE Bot SDK to get a rich menu image
        pass
