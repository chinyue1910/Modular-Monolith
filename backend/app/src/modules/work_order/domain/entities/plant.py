from dataclasses import dataclass, field
from datetime import time
from typing import Literal

from src.modules.notification.application.events import NotificationTriggeredEvent
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import NotificationConfig
from .device import Device
from .notification import Notification


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    devices: list[Device] = field(
        default_factory=list, metadata={"description": "案場下的設備列表"}
    )
    notification: Notification = field(
        default_factory=Notification, metadata={"description": "案場下的通知設定"}
    )

    def update_notification(
        self,
        channels: list[Literal["email", "line"]] | None,
        reject_notify: bool,
        dispatch_notify: bool,
        dispatch_offset_minutes: int | None,
        dispatch_notify_at: time | None,
        overdue_notify: bool,
        overdue_offset_minutes: int | None,
        overdue_notify_at: time | None,
        cancel_notify: bool,
    ) -> None:
        self.notification = Notification(
            channels=channels,
            reject_notify=reject_notify,
            dispatch_notify=NotificationConfig(
                offset_minutes=dispatch_offset_minutes or 0,
                notify_at=dispatch_notify_at,
            )
            if dispatch_notify
            else None,
            overdue_notify=NotificationConfig(
                offset_minutes=overdue_offset_minutes or 0,
                notify_at=overdue_notify_at,
            )
            if overdue_notify
            else None,
            cancel_notify=cancel_notify,
        )

    def notify(
        self,
        correlation_id: GenericUUID,
        aggregate_root: AggregateRoot,
        notifyee_id: GenericUUID,
        notify_channel: Literal["email", "line", "notify"],
        notify_message: str,
    ) -> None:
        self.register_event(
            NotificationTriggeredEvent(
                correlation_id=correlation_id,
                aggregate_id=aggregate_root.id,
                aggregate_type=aggregate_root.__class__.__name__,
                event_type=NotificationTriggeredEvent.__name__,
                notify_channel=notify_channel,
                notifyee_id=notifyee_id,
                notify_message=notify_message,
            )
        )
