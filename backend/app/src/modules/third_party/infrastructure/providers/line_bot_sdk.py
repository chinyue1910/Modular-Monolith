import io
import mimetypes

from fastapi import HTTPException
from linebot.v3.messaging import (
    ApiClient,
    Configuration,
    MessagingApi,
    MessagingApiBlob,
    ReplyMessageRequest,
    PushMessageRequest,
)
from linebot.v3.messaging.exceptions import ApiException
from linebot.v3.messaging.models import (
    ImageMessage,
    TextMessage,
    RichMenuBatchLinkOperation,
    RichMenuBatchRequest,
    RichMenuRequest,
)
from src.modules.shared.domain.value_objects import FileObject

from ...application.providers import LineBotAPIProvider
from ...domain.entities import LineBot, RichMenu
from ...domain.value_object import RichMenuType
from src.config import default_settings


class LineBotSDKProvider(LineBotAPIProvider):
    async def create_rich_menu(
        self, line_bot: LineBot, rich_menu_type: RichMenuType, rich_menu_setting: str
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                rich_menu_request = RichMenuRequest.from_json(rich_menu_setting)
                messaging_api.validate_rich_menu_object(rich_menu_request=rich_menu_request)
                response = messaging_api.create_rich_menu(rich_menu_request=rich_menu_request)
                line_bot.create_rich_menu(
                    rich_menu_id=response.rich_menu_id,
                    rich_menu_setting=rich_menu_setting,
                    rich_menu_type=rich_menu_type,
                )

            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"Rich Menu 建立錯誤: {ex.reason}"
                )

    async def upload_rich_menu_image(
        self, line_bot: LineBot, rich_menu: RichMenu, rich_menu_image: FileObject
    ) -> LineBot:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)
            messaging_api_blob = MessagingApiBlob(api_client=api_client)

            try:
                messaging_api_blob.set_rich_menu_image(
                    rich_menu_id=rich_menu.rich_menu_id,
                    body=rich_menu_image.to_bytes(),
                    _headers={"Content-Type": rich_menu_image.content_type},
                )

                deprecated_rich_menu = next(
                    (
                        deprecated_rich_menu
                        for deprecated_rich_menu in line_bot.rich_menus
                        if deprecated_rich_menu.rich_menu_type == rich_menu.rich_menu_type
                        and deprecated_rich_menu.image is not None
                    ),
                    None,
                )

                if deprecated_rich_menu:
                    messaging_api.rich_menu_batch(
                        rich_menu_batch_request=RichMenuBatchRequest(
                            operations=[
                                RichMenuBatchLinkOperation(
                                    var_from=deprecated_rich_menu.rich_menu_id,  # type: ignore[arg-type]
                                    to=rich_menu.rich_menu_id,
                                )
                            ],
                            resumeRequestKey=None,
                        )
                    )
                    line_bot.remove_rich_menu(deprecated_rich_menu)

                line_bot.add_rich_menu_image(rich_menu, rich_menu_image.filename)
                if rich_menu.rich_menu_type == RichMenuType.DEFAULT:
                    messaging_api.set_default_rich_menu(rich_menu_id=rich_menu.rich_menu_id)

                return line_bot

            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"Rich Menu 圖片上傳錯誤: {ex.reason}"
                )

    async def get_rich_menu_image(self, line_bot: LineBot, rich_menu: RichMenu) -> FileObject:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api_blob = MessagingApiBlob(api_client=api_client)

            try:
                rich_menu_image_response = messaging_api_blob.get_rich_menu_image(
                    rich_menu_id=rich_menu.rich_menu_id
                )
                return FileObject(
                    filename=rich_menu.image or "",
                    content_type=mimetypes.guess_type(rich_menu.image or "")[0]
                    or "application/octet-stream",
                    stream=io.BytesIO(rich_menu_image_response),
                    size=len(rich_menu_image_response),
                )

            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"Rich Menu 圖片取得錯誤: {ex.reason}"
                )

    async def set_rich_menu(self, line_bot: LineBot, user_id: str, rich_menu: RichMenu) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.link_rich_menu_id_to_user(
                    user_id=user_id, rich_menu_id=rich_menu.rich_menu_id
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"設定預設 Rich Menu 錯誤: {ex.reason}"
                )

    async def toggle_rich_menu(self, line_bot: LineBot, user_id: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                current_rich_menu_id = messaging_api.get_rich_menu_id_of_user(
                    user_id=user_id
                ).rich_menu_id

                if not line_bot.rich_menu_default or not line_bot.rich_menu_member:
                    raise HTTPException(
                        status_code=400, detail="Rich Menu 切換錯誤: 尚未設定完整的 Rich Menu。"
                    )

                match current_rich_menu_id:
                    case line_bot.rich_menu_default.rich_menu_id:
                        messaging_api.link_rich_menu_id_to_user(
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_member.rich_menu_id,
                        )
                    case line_bot.rich_menu_member.rich_menu_id:
                        messaging_api.link_rich_menu_id_to_user(
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
                    case _:
                        messaging_api.link_rich_menu_id_to_user(
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
            except ApiException as ex:
                if ex.status == 404:
                    if line_bot.rich_menu_default:
                        messaging_api.link_rich_menu_id_to_user(
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
                    elif line_bot.rich_menu_member:
                        messaging_api.link_rich_menu_id_to_user(
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_member.rich_menu_id,
                        )

    async def reply_text_message(self, line_bot: LineBot, reply_token: str, text: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.reply_message(
                    ReplyMessageRequest(
                        replyToken=reply_token,
                        messages=[TextMessage(quickReply=None, text=text, quoteToken=None)],
                        notificationDisabled=False,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"回覆文字訊息錯誤: {ex.reason}"
                )

    async def reply_image_message(
        self, line_bot: LineBot, reply_token: str, image_url: str, preview_image_url: str
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.reply_message(
                    ReplyMessageRequest(
                        replyToken=reply_token,
                        messages=[
                            ImageMessage(
                                quickReply=None,
                                originalContentUrl=image_url,
                                previewImageUrl=preview_image_url,
                            )
                        ],
                        notificationDisabled=False,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"回覆圖片訊息錯誤: {ex.reason}"
                )

    async def reply_binding_url(self, line_bot: LineBot, user_id: str, reply_token: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                response = messaging_api.issue_link_token(user_id)
                messaging_api.reply_message(
                    ReplyMessageRequest(
                        replyToken=reply_token,
                        messages=[
                            TextMessage(
                                quickReply=None,
                                text=f"請點擊以下連結綁定您的 LINE 帳號：\n {default_settings.FRONTEND_HOST}?linkToken={response.link_token}",
                                quoteToken=None,
                            )
                        ],
                        notificationDisabled=False,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"回覆綁定網址錯誤: {ex.reason}"
                )

    async def push_message(self, line_bot: LineBot, to: str, text: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.push_message(
                    PushMessageRequest(
                        to=to,
                        messages=[TextMessage(quickReply=None, text=text, quoteToken=None)],
                        notificationDisabled=False,
                        customAggregationUnits=None,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"推送訊息錯誤: {ex.reason}"
                )

    async def get_profile(self, line_bot: LineBot, user_id: str) -> str:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                profile_response = messaging_api.get_profile(user_id=user_id)
                return profile_response.display_name

            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status or 500, detail=f"取得使用者資料錯誤: {ex.reason}"
                )
