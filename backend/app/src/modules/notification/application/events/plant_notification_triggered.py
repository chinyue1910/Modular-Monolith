from dataclasses import dataclass, field
from typing import Literal

from src.modules.notification.application import notification_module
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ...application.providers import EmailProvider, NotifyProvider, LineBotAPIProvider
from ...domain.repositories import UserRepository, LineBotRepository
from ...domain.value_object import WorkOrderMessage


@dataclass(kw_only=True)
class PlantNotificationTriggeredEvent(DomainEvent):
    notifyee_id: GenericUUID = field(metadata={"description": "被通知人ID"})
    notify_channel: Literal["email", "line", "notify"] = field(metadata={"description": "通知渠道"})
    notify_message: str = field(metadata={"description": "通知訊息"})


@notification_module.add_domain_event_handler(PlantNotificationTriggeredEvent)
async def plant_notification_triggered(
    event: PlantNotificationTriggeredEvent,
    user_repository: UserRepository,
    line_bot_repository: LineBotRepository,
    email_provider: EmailProvider,
    notify_provider: NotifyProvider,
    line_bot_api_provider: LineBotAPIProvider,
) -> None:
    if (user := await user_repository.get_by_id(event.notifyee_id)) is None:
        return

    match event.notify_channel:
        case "email":
            email_provider.send_email(
                to=user.email,
                subject="維運管理訊息通知",
                message=event.notify_message,
            )
        case "line":
            line_bots = await line_bot_repository.get_by_plant_id(event.aggregate_id)

            for line_bot in line_bots:
                if not line_bot.is_verified:
                    continue

                line_account = next(
                    (
                        line_account
                        for line_account in line_bot.line_accounts
                        if line_account.user_id == event.notifyee_id and line_account.active
                    ),
                    None,
                )

                if line_account is None:
                    continue

                await line_bot_api_provider.push_message(
                    line_bot=line_bot,
                    to=line_account.line_id,
                    text=event.notify_message,
                )
        case "notify":
            await notify_provider.send_personal_message(
                account=user.account,
                message=WorkOrderMessage(message=event.notify_message),
            )
