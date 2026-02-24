from src.modules.alarm.domain.events import AlertRuleTriggeredEvent
from src.modules.alarm.domain.value_objects import AlertSeverity
from src.modules.notification.application import notification_module

from ...domain.repositories import UserRepository, LineBotRepository
from ..providers import EmailProvider, NotifyProvider, LineBotAPIProvider
from ...domain.value_object import AlarmMessage


@notification_module.register_handler(AlertRuleTriggeredEvent)
async def alert_rule_triggered(
    event: AlertRuleTriggeredEvent,
    user_repository: UserRepository,
    line_bot_repository: LineBotRepository,
    email_provider: EmailProvider,
    notify_provider: NotifyProvider,
    line_bot_api_provider: LineBotAPIProvider,
) -> None:
    users = await user_repository.get_all()

    for user in users:
        if (
            plant := next((plant for plant in user.plants if plant.id == event.plant_id), None)
        ) is None:
            continue

        match event.alert_severity:
            case AlertSeverity.low:
                if user.alert_severity is None:
                    continue

            case AlertSeverity.medium:
                if user.alert_severity not in [AlertSeverity.medium, AlertSeverity.high]:
                    continue

            case AlertSeverity.high:
                if user.alert_severity not in [AlertSeverity.high]:
                    continue

        for channel in event.notify_channels:
            match channel:
                case "email":
                    email_provider.send_email(
                        to=user.email,
                        subject=f"{plant.name} 警報通知",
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
                                if line_account.user_id == user.id and line_account.active
                            ),
                            None,
                        )

                        if line_account is None:
                            continue

                        await line_bot_api_provider.push_message(
                            line_bot=line_bot,
                            to=line_account.line_id,
                            text=f"【{plant.name}】{event.notify_message}",
                        )
                case "notify":
                    await notify_provider.send_broadcast_message(
                        account=user.account,
                        message=AlarmMessage(
                            id=event.alert_record_id,
                            event_msg=event.notify_message,
                            created_at=event.occurred_on,
                            plant_name=plant.name,
                        ),
                    )
