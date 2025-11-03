from linebot.v3.webhook import WebhookPayload
from linebot.v3.webhooks.models import (
    AccountLinkEvent,
    Event,
    FollowEvent,
    LinkContent,
    MessageEvent,
    PostbackContent,
    PostbackEvent,
    TextMessageContent,
    UserSource,
)
import base64

from src.modules.third_party.application.commands import (
    ToggleRichMenuCommand,
    VerifyLineBotCommand,
    ReplyIntroductionCommand,
    SetFollowerRichMenuCommand,
    MemberBindingCommand,
    AccountLinkCommand,
)
from src.modules.third_party.domain.value_object import Action

from ..schemas.line_bot_setting import PostBackData
from .application import Application


class LineBotWebhookProcessor:
    def __init__(self, application: Application):
        self._application = application

    async def __process_text_message(
        self, channel_id: str, user_id: str, message: TextMessageContent
    ):
        match Action(message.text):
            case Action.ToggleRichMenu:
                command = ToggleRichMenuCommand(channel_id=channel_id, user_id=user_id)
                await self._application.execute_command(command)
            case Action.MaintainOverview:
                pass
            case Action.WorkOrderList:
                pass
            case Action.AlarmList:
                pass
            case Action.PowerConsumption:
                pass
            case Action.PowerGeneration:
                pass

    async def __process_postback(
        self, channel_id: str, user_id: str, reply_token: str, postback: PostbackContent
    ):
        match Action(PostBackData.model_validate_json(postback.data).action):
            case Action.Introduction:
                command = ReplyIntroductionCommand(channel_id=channel_id, reply_token=reply_token)
                await self._application.execute_command(command)
            case Action.MemberBinding:
                command = MemberBindingCommand(
                    channel_id=channel_id, user_id=user_id, reply_token=reply_token
                )
                await self._application.execute_command(command)

    async def __process_follow(self, channel_id: str, user_id: str):
        command = SetFollowerRichMenuCommand(channel_id=channel_id, user_id=user_id)
        await self._application.execute_command(command)

    async def __process_account_link(self, channel_id: str, user_id: str, link: LinkContent):
        command = AccountLinkCommand(
            channel_id=channel_id,
            user_id=user_id,
            success=(link.result == "ok"),
            two_factor_secret=base64.b64decode(link.nonce).decode("utf-8"),
        )
        await self._application.execute_command(command)

    async def __handle_event(self, channel_id: str, event: Event):
        if (
            isinstance(event, MessageEvent)
            and isinstance(event.source, UserSource)
            and isinstance(event.message, TextMessageContent)
            and event.source.user_id
        ):
            await self.__process_text_message(channel_id, event.source.user_id, event.message)

        if (
            isinstance(event, PostbackEvent)
            and isinstance(event.source, UserSource)
            and isinstance(event.postback, PostbackContent)
            and event.source.user_id
            and event.reply_token
        ):
            await self.__process_postback(
                channel_id, event.source.user_id, event.reply_token, event.postback
            )

        if (
            isinstance(event, FollowEvent)
            and isinstance(event.source, UserSource)
            and event.source.user_id
        ):
            await self.__process_follow(channel_id, event.source.user_id)

        if (
            isinstance(event, AccountLinkEvent)
            and isinstance(event.source, UserSource)
            and isinstance(event.link, LinkContent)
            and event.source.user_id
        ):
            await self.__process_account_link(channel_id, event.source.user_id, event.link)

    async def process_webhook_events(self, channel_id: str, events: WebhookPayload | list):
        if isinstance(events, list):
            for event in events:
                await self.__handle_event(channel_id, event)
        elif isinstance(events.events, list):
            for event in events.events:
                await self.__handle_event(channel_id, event)
        else:
            command = VerifyLineBotCommand(channel_id=channel_id)
            await self._application.execute_command(command)
