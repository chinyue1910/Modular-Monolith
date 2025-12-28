import base64
from typing import cast

from linebot.v3.webhook import WebhookPayload  # pyright: ignore[reportMissingTypeStubs]
from linebot.v3.webhooks.models import (  # pyright: ignore[reportMissingTypeStubs]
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

from src.modules.notification.application.commands import (
    AccountLinkCommand,
    MemberBindingCommand,
    ReplyIntroductionCommand,
    SetFollowerRichMenuCommand,
    ToggleRichMenuCommand,
    VerifyLineBotCommand,
)
from src.modules.notification.domain.value_object import Action
from src.seedwork.infrastructure import Application

from ..schemas.line_bot_setting import PostBackData


class LineBotWebhookProcessor:
    def __init__(self, application: Application, proxy_header_host: str):
        self._application: Application = application
        self._host: str = proxy_header_host

    async def __process_text_message(
        self, channel_id: str, user_id: str, message: TextMessageContent
    ):
        match Action(message.text):
            case Action.ToggleRichMenu:
                command = ToggleRichMenuCommand(channel_id=channel_id, user_id=user_id)
                await self._application.execute_command(command)
            case Action.MaintenanceOverview:
                pass
            case Action.WorkOrderList:
                pass
            case Action.AlarmList:
                pass
            case Action.PowerConsumption:
                pass
            case Action.PowerGeneration:
                pass
            case _:
                pass

    async def __process_postback(
        self, channel_id: str, user_id: str, reply_token: str, postback: PostbackContent
    ):
        match Action(PostBackData.model_validate_json(postback.data).action):
            case Action.Introduction:
                command = ReplyIntroductionCommand(
                    channel_id=channel_id, reply_token=reply_token, host=self._host
                )
                await self._application.execute_command(command)
            case Action.MemberBinding:
                command = MemberBindingCommand(
                    channel_id=channel_id,
                    user_id=user_id,
                    reply_token=reply_token,
                    base_url=f"{self._host}/line_bot_setting",
                )
                await self._application.execute_command(command)
            case _:
                pass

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
            and event.source.user_id
        ):
            await self.__process_account_link(channel_id, event.source.user_id, event.link)

    async def process_webhook_events(self, channel_id: str, events: WebhookPayload | list[Event]):
        webhook_events: list[Event] = (
            events if isinstance(events, list) else cast(list[Event], events.events)
        )

        if len(webhook_events):
            for webhook_event in webhook_events:
                await self.__handle_event(channel_id, webhook_event)
        else:
            command = VerifyLineBotCommand(channel_id=channel_id)
            await self._application.execute_command(command)
