import base64
from datetime import datetime
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from linebot.v3 import WebhookParser
from linebot.v3.messaging import (
    ApiClient,
    Configuration,
    MessagingApi,
    PushMessageRequest,
    ReplyMessageRequest,
)
from linebot.v3.messaging.exceptions import ApiException
from linebot.v3.messaging.models import ImageMessage, TextMessage
from linebot.v3.webhooks.models import (
    AccountLinkEvent,
    FollowEvent,
    MessageEvent,
    PostbackContent,
    PostbackEvent,
    TextMessageContent,
    UserSource,
)

from src.config import default_settings, security_settings
from src.database import SessionDep
from src.model.rich_menu import RichMenuType
from src.repository import LineAccountRepositoryDep, LineBotRepositoryDep, UserRepositoryDep
from src.schema.line import Action, PostBackData

if TYPE_CHECKING:
    from src.model import LineBot


class LineHandlerService:
    def __init__(
        self,
        session: SessionDep,
        line_bot_repository: LineBotRepositoryDep,
        line_account_repository: LineAccountRepositoryDep,
        user_repository: UserRepositoryDep,
        request: Request,
    ):
        self.session = session
        self.line_bot_repository = line_bot_repository
        self.line_account_repository = line_account_repository
        self.user_repository = user_repository
        self.base_url = str(request.base_url).replace("http:", "https:")

    async def __set_rich_menu(
        self,
        messaging_api: MessagingApi,
        source: UserSource,
        line_bot: "LineBot",
        type: RichMenuType = RichMenuType.DEFAULT,
    ):
        match type:
            case RichMenuType.DEFAULT:
                if line_bot.rich_menu_default:
                    messaging_api.link_rich_menu_id_to_user(
                        user_id=source.user_id, rich_menu_id=line_bot.rich_menu_default.rich_menu_id
                    )
            case RichMenuType.MEMBER:
                if line_bot.rich_menu_member:
                    messaging_api.link_rich_menu_id_to_user(
                        user_id=source.user_id, rich_menu_id=line_bot.rich_menu_member.rich_menu_id
                    )

    async def handle_message_event(
        self,
        messaging_api: MessagingApi,
        source: UserSource,
        message: TextMessageContent,
        line_bot: "LineBot",
    ):
        match message.text:
            case Action.ToggleRichMenu:
                try:
                    response = messaging_api.get_rich_menu_id_of_user(source.user_id)
                    if response.rich_menu_id == line_bot.rich_menu_default.rich_menu_id:
                        await self.__set_rich_menu(
                            messaging_api, source, line_bot, RichMenuType.MEMBER
                        )
                    elif response.rich_menu_id == line_bot.rich_menu_member.rich_menu_id:
                        await self.__set_rich_menu(
                            messaging_api, source, line_bot, RichMenuType.DEFAULT
                        )
                except ApiException as ex:
                    if ex.status == status.HTTP_404_NOT_FOUND:
                        if line_bot.rich_menu_default:
                            await self.__set_rich_menu(
                                messaging_api, source, line_bot, RichMenuType.DEFAULT
                            )
                        else:
                            await self.__set_rich_menu(
                                messaging_api, source, line_bot, RichMenuType.MEMBER
                            )
            case _:
                ...

    async def __reply_introduction(self, messaging_api: MessagingApi, reply_token: str):
        messaging_api.reply_message(
            ReplyMessageRequest(
                reply_token=reply_token,
                messages=[
                    ImageMessage(
                        original_content_url=f"{self.base_url}static/introduction.png",
                        preview_image_url=f"{self.base_url}static/introduction.png",
                    )
                ],
            )
        )

    async def __reply_member_binding(
        self,
        messaging_api: MessagingApi,
        reply_token: str,
        source: UserSource,
        line_bot: "LineBot",
    ):
        # 已是該 LINE Bot 的會員，切換 Rich Menu
        if source.user_id in {
            line_account.line_id for line_account in line_bot.active_line_accounts
        }:
            await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.MEMBER)

            return messaging_api.reply_message(
                ReplyMessageRequest(
                    reply_token=reply_token,
                    messages=[TextMessage(text="您已經是會員了喔！")],
                )
            )

        # 已是該 LINE Bot 的會員，但遭管理員停用，需聯繫管理員開通
        if source.user_id in {
            line_account.line_id for line_account in line_bot.inactive_line_accounts
        }:
            await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.DEFAULT)

            return messaging_api.reply_message(
                ReplyMessageRequest(
                    reply_token=reply_token,
                    messages=[TextMessage(text="您已經綁定過了，請聯繫管理員。")],
                )
            )

        line_account = await self.line_account_repository.get_by_line_id(source.user_id)
        # 已綁定 line 帳號，直接關聯 LINE Bot
        if line_account:
            await self.line_bot_repository.link_line_account(
                line_bot_id=line_bot.id, line_account=line_account
            )
            await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.MEMBER)
            return messaging_api.reply_message(
                ReplyMessageRequest(
                    reply_token=reply_token,
                    messages=[TextMessage(text="您已成功綁定 LINE 帳號！")],
                )
            )
        # 未綁定 line 帳號，發送綁定連結
        else:
            response = messaging_api.issue_link_token(source.user_id)
            return messaging_api.reply_message(
                ReplyMessageRequest(
                    reply_token=reply_token,
                    messages=[
                        TextMessage(
                            text=f"請點擊以下連結綁定您的 LINE 帳號：\n \
                                {default_settings.FRONTEND_HOST}?linkToken={response.link_token}"
                        )
                    ],
                )
            )

    async def handle_postback_event(
        self,
        messaging_api: MessagingApi,
        event: PostbackEvent,
        source: UserSource,
        postback: PostbackContent,
        line_bot: "LineBot",
    ):
        postback_data = PostBackData.model_validate_json(postback.data)

        match postback_data.action:
            case Action.Introduction:
                await self.__reply_introduction(messaging_api, event.reply_token)
            case Action.MemberBinding:
                await self.__reply_member_binding(
                    messaging_api, event.reply_token, source, line_bot
                )
            case _:
                ...

    async def handle_follow_event(
        self, messaging_api: MessagingApi, source: UserSource, line_bot: "LineBot"
    ):
        # 已是該 LINE Bot 的會員，切換 Rich Menu
        if source.user_id in {
            line_account.line_id for line_account in line_bot.active_line_accounts
        }:
            return await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.MEMBER)

        await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.DEFAULT)

    async def handle_account_link_event(
        self,
        messaging_api: MessagingApi,
        event: AccountLinkEvent,
        source: UserSource,
        line_bot: "LineBot",
    ):
        if event.link.result != "ok":
            return messaging_api.push_message(
                PushMessageRequest(
                    to=source.user_id,
                    messages=[TextMessage(text="帳號綁定失敗，請稍後再試。")],
                )
            )

        two_factor = base64.b64decode(event.link.nonce).decode("utf-8")
        user = await self.user_repository.get_by_two_factor(two_factor)
        if not user:
            return messaging_api.push_message(
                PushMessageRequest(
                    to=source.user_id,
                    messages=[TextMessage(text="帳號綁定失敗，請稍後再試。")],
                )
            )

        line_account = await self.line_account_repository.create(
            {"line_id": source.user_id, "user_id": user.id}
        )

        await self.line_bot_repository.link_line_account(
            line_bot_id=line_bot.id, line_account_id=line_account.id
        )

        self.session.commit()

        await self.__set_rich_menu(messaging_api, source, line_bot, RichMenuType.MEMBER)

        return messaging_api.push_message(
            PushMessageRequest(
                to=source.user_id,
                messages=[TextMessage(text="帳號綁定成功！")],
            )
        )

    async def process_webhook(self, channel_id: str, body: str, x_line_signature: str):
        line_bot = await self.line_bot_repository.get_by_channel_id(channel_id)
        if not line_bot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="LINE Bot 不存在")

        events = WebhookParser(channel_secret=line_bot.channel_secret).parse(body, x_line_signature)

        if line_bot.verified_at is None:
            await self.line_bot_repository.update(line_bot, {"verified_at": datetime.now()})
            self.session.commit()

        if not events:
            return

        with ApiClient(
            configuration=Configuration(access_token=line_bot.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)
            for event in events:
                match event:
                    case MessageEvent(source=UserSource(), message=TextMessageContent()):
                        await self.handle_message_event(
                            messaging_api, event.source, event.message, line_bot
                        )
                    case PostbackEvent(source=UserSource(), postback=PostbackContent()):
                        await self.handle_postback_event(
                            messaging_api, event, event.source, event.postback, line_bot
                        )
                    case FollowEvent():
                        await self.handle_follow_event(messaging_api, event.source, line_bot)
                    case AccountLinkEvent():
                        await self.handle_account_link_event(
                            messaging_api, event, event.source, line_bot
                        )
                    case _:
                        continue

    async def link_line_account(self, form_data: OAuth2PasswordRequestForm) -> str:
        user = await self.user_repository.get_by_account(account=form_data.username)
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "帳號或密碼錯誤。")

        if not security_settings.pwd_context.verify(form_data.password, user.password):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "帳號或密碼錯誤。")

        if user.verified_at is None:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "請先驗證您的帳號。")

        return base64.b64encode(user.two_factor.encode("utf-8")).decode("utf-8")


LineHandlerServiceDep = Annotated[LineHandlerService, Depends(LineHandlerService)]
