from dataclasses import dataclass

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID
from src.config import default_settings

from ...domain.entities import LineBot
from ...domain.repositories import LineBotRepository, UserRepository
from ..providers import LineBotAPIProvider
from src.modules.shared.application.providers import EventBus
from ...domain.value_object import (
    WebhookMessageEvent,
    WebhookPostbackEvent,
    WebhookFollowEvent,
    WebhookAccountLinkEvent,
    Action,
)


@dataclass(kw_only=True)
class ProcessWebhookCommand(Command):
    channel_id: str
    body: str
    x_line_signature: str


@third_party_module.add(ProcessWebhookCommand)
async def process_webhook(
    command: ProcessWebhookCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
    event_bus: EventBus,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    line_bot.verify()
    await line_bot_repository.persist(line_bot)

    events = await line_bot_api_provider.process_webhook(
        line_bot=line_bot,
        body=command.body,
        x_line_signature=command.x_line_signature,
    )

    for event in events:
        match event:
            case WebhookMessageEvent():
                match event.action:
                    case Action.ToggleRichMenu:
                        await line_bot_api_provider.toggle_rich_menu(
                            line_bot=line_bot, user_id=event.user_id
                        )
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
            case WebhookPostbackEvent():
                match event.action:
                    case Action.Introduction:
                        await line_bot_api_provider.reply_image_message(
                            line_bot=line_bot,
                            reply_token=event.reply_token,
                            image_url=f"{default_settings.BACKEND_HOST}/static/introduction.png",
                            preview_image_url=f"{default_settings.BACKEND_HOST}/static/introduction.png",
                        )
                    case Action.MemberBinding:
                        pass
            case WebhookFollowEvent():
                pass
            case WebhookAccountLinkEvent():
                pass
