from dataclasses import dataclass, field
from typing import Literal

from src.modules.notification.application import notification_module
from src.modules.shared.application.providers import OtpProvider
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ...application.providers import EmailProvider, NotifyProvider
from ...domain.repositories import UserRepository
from ...domain.value_object import WorkOrderMessage, NotifyType, PermissionMessage


@dataclass(kw_only=True)
class NotificationTriggeredEvent(DomainEvent):
    notify_type: NotifyType | None = field(default=None, metadata={"description": "通知類型"})
    notifyee_id: GenericUUID = field(metadata={"description": "被通知人ID"})
    notify_channel: Literal["email", "line", "notify"] = field(metadata={"description": "通知渠道"})
    notify_subject: str | None = field(default=None, metadata={"description": "通知標題"})
    notify_message: str = field(metadata={"description": "通知訊息"})

    def __post_init__(self) -> None:
        if self.notify_channel == "email" and self.notify_subject is None:
            raise ValueError("notify_subject is required when notify_channel is email")

        if self.notify_channel == "notify" and self.notify_type is None:
            raise ValueError("notify_type is required when notify_channel is notify")


@notification_module.add_domain_event_handler(NotificationTriggeredEvent)
async def plant_notification_triggered(
    event: NotificationTriggeredEvent,
    user_repository: UserRepository,
    email_provider: EmailProvider,
    otp_provider: OtpProvider,
    notify_provider: NotifyProvider,
) -> None:
    if (user := await user_repository.get_by_id(event.notifyee_id)) is None:
        return

    match event.notify_channel:
        case "email":
            if event.notify_subject is None:
                raise ValueError("notify_subject is required when notify_channel is email")

            email_provider.send_email(
                to=user.email,
                subject=event.notify_subject,
                message=event.notify_message,
            )
        case "line":
            await otp_provider.send_otp(
                to=user.line_id,
                otp="123456",
            )
        case "notify":
            if event.notify_type is None:
                raise ValueError("notify_type is required when notify_channel is notify")

            match event.notify_type:
                case NotifyType.WORK_ORDER:
                    await notify_provider.send_personal_message(
                        account=user.account,
                        message=WorkOrderMessage(message=event.notify_message),
                    )
                case NotifyType.PERMISSION:
                    await notify_provider.send_personal_message(
                        account=user.account,
                        message=PermissionMessage(message=event.notify_message),
                    )
                case _:
                    raise ValueError("Invalid notify_type")
