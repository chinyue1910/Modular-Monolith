import io
import mimetypes
from typing import cast, override

from fastapi import HTTPException
from linebot.v3.messaging import (  # pyright: ignore[reportMissingTypeStubs]
    ApiClient,
    Configuration,
    MessagingApi,
    MessagingApiBlob,
    PushMessageRequest,
    ReplyMessageRequest,
)
from linebot.v3.messaging.exceptions import ApiException  # pyright: ignore[reportMissingTypeStubs]
from linebot.v3.messaging.models import (  # pyright: ignore[reportMissingTypeStubs]
    ImageMessage,
    RichMenuBatchLinkOperation,
    RichMenuBatchRequest,
    RichMenuRequest,
    TextMessage,
)
from src.modules.shared.domain.value_objects import FileObject

from ...application.providers import LineBotAPIProvider
from ...domain.entities import LineBot, RichMenu
from ...domain.value_object import RichMenuType


class LineBotSDKProvider(LineBotAPIProvider):
    @override
    async def create_rich_menu(self, line_bot: LineBot, rich_menu_setting: str) -> str:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                rich_menu_request = RichMenuRequest.from_json(rich_menu_setting)
                messaging_api.validate_rich_menu_object(rich_menu_request=rich_menu_request)  # pyright: ignore[reportUnknownMemberType]
                response = messaging_api.create_rich_menu(rich_menu_request=rich_menu_request)  # pyright: ignore[reportUnknownMemberType]
                return response.rich_menu_id

            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"Rich Menu 建立錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def set_rich_menu_type(
        self, line_bot: LineBot, original_rich_menu: RichMenu, new_rich_menu: RichMenu
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.rich_menu_batch(  # pyright: ignore[reportUnknownMemberType]
                    rich_menu_batch_request=RichMenuBatchRequest(
                        operations=[
                            RichMenuBatchLinkOperation(  # pyright: ignore[reportCallIssue]
                                var_from=original_rich_menu.rich_menu_id,  # pyright: ignore[reportCallIssue]
                                to=new_rich_menu.rich_menu_id,
                            )
                        ],
                        resumeRequestKey=None,
                    )
                )
                if original_rich_menu.rich_menu_type == RichMenuType.DEFAULT:
                    messaging_api.set_default_rich_menu(rich_menu_id=new_rich_menu.rich_menu_id)  # pyright: ignore[reportUnknownMemberType]
            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"設定預設 Rich Menu 錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def upload_rich_menu_image(
        self, line_bot: LineBot, rich_menu: RichMenu, rich_menu_image: FileObject
    ):
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api_blob = MessagingApiBlob(api_client=api_client)

            try:
                messaging_api_blob.set_rich_menu_image(  # pyright: ignore[reportUnknownMemberType]
                    rich_menu_id=rich_menu.rich_menu_id,
                    body=rich_menu_image.to_bytes(),
                    _headers={"Content-Type": rich_menu_image.content_type},
                )

                line_bot.add_rich_menu_image(rich_menu, rich_menu_image.filename)

            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"Rich Menu 圖片上傳錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def get_rich_menu_image(self, line_bot: LineBot, rich_menu: RichMenu) -> FileObject:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api_blob = MessagingApiBlob(api_client=api_client)

            try:
                rich_menu_image_response = messaging_api_blob.get_rich_menu_image(  # pyright: ignore[reportUnknownMemberType]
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
                    status_code=cast(int, ex.status),
                    detail=f"Rich Menu 圖片取得錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def set_user_rich_menu(
        self, line_bot: LineBot, user_id: str, rich_menu: RichMenu
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                    user_id=user_id, rich_menu_id=rich_menu.rich_menu_id
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"設定預設 Rich Menu 錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def toggle_rich_menu(self, line_bot: LineBot, user_id: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                current_rich_menu_id = messaging_api.get_rich_menu_id_of_user(  # pyright: ignore[reportUnknownMemberType]
                    user_id=user_id
                ).rich_menu_id

                if not line_bot.rich_menu_default or not line_bot.rich_menu_member:
                    raise HTTPException(
                        status_code=400, detail="Rich Menu 切換錯誤: 尚未設定完整的 Rich Menu。"
                    )

                match current_rich_menu_id:
                    case line_bot.rich_menu_default.rich_menu_id:
                        messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_member.rich_menu_id,
                        )
                    case line_bot.rich_menu_member.rich_menu_id:
                        messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
                    case _:
                        messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
            except ApiException as ex:
                if cast(int, ex.status) == 404:
                    if line_bot.rich_menu_default:
                        messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_default.rich_menu_id,
                        )
                    elif line_bot.rich_menu_member:
                        messaging_api.link_rich_menu_id_to_user(  # pyright: ignore[reportUnknownMemberType]
                            user_id=user_id,
                            rich_menu_id=line_bot.rich_menu_member.rich_menu_id,
                        )

    @override
    async def reply_text_message(self, line_bot: LineBot, reply_token: str, text: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.reply_message(  # pyright: ignore[reportUnknownMemberType, reportUnusedCallResult]
                    ReplyMessageRequest(
                        replyToken=reply_token,
                        messages=[TextMessage(quickReply=None, text=text, quoteToken=None)],
                        notificationDisabled=False,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"回覆文字訊息錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def reply_image_message(
        self, line_bot: LineBot, reply_token: str, image_url: str, preview_image_url: str
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.reply_message(  # pyright: ignore[reportUnknownMemberType, reportUnusedCallResult]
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
                    status_code=cast(int, ex.status),
                    detail=f"回覆圖片訊息錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def reply_binding_url(
        self, line_bot: LineBot, user_id: str, reply_token: str, base_url: str
    ) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                response = messaging_api.issue_link_token(user_id)  # pyright: ignore[reportUnknownMemberType]
                messaging_api.reply_message(  # pyright: ignore[reportUnknownMemberType, reportUnusedCallResult]
                    ReplyMessageRequest(
                        replyToken=reply_token,
                        messages=[
                            TextMessage(
                                quickReply=None,
                                text=f"請點擊以下連結綁定您的 LINE 帳號：\n {base_url}?linkToken={response.link_token}",
                                quoteToken=None,
                            )
                        ],
                        notificationDisabled=False,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"回覆綁定網址錯誤: {cast(str, ex.reason)}",
                )

    @override
    async def push_message(self, line_bot: LineBot, to: str, text: str) -> None:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                messaging_api.push_message(  # pyright: ignore[reportUnknownMemberType, reportUnusedCallResult]
                    PushMessageRequest(
                        to=to,
                        messages=[TextMessage(quickReply=None, text=text, quoteToken=None)],
                        notificationDisabled=False,
                        customAggregationUnits=None,
                    )
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status), detail=f"推送訊息錯誤: {cast(str, ex.reason)}"
                )

    @override
    async def get_profile(self, line_bot: LineBot, user_id: str) -> str:
        with ApiClient(
            configuration=Configuration(access_token=line_bot.credentials.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)

            try:
                profile_response = messaging_api.get_profile(user_id=user_id)  # pyright: ignore[reportUnknownMemberType]
                return profile_response.display_name

            except ApiException as ex:
                raise HTTPException(
                    status_code=cast(int, ex.status),
                    detail=f"取得使用者資料錯誤: {cast(str, ex.reason)}",
                )
