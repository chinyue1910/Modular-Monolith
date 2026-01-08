from dataclasses import dataclass, field
from datetime import time
from typing import Literal

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    PlantNotificationTriggeredEvent,
    PlantDispatchNotificationUpdatedEvent,
    PlantOverdueNotificationUpdatedEvent,
)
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
        notification = Notification(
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
        if (
            self.notification.dispatch_notify is not None
            and self.notification.dispatch_notify != notification.dispatch_notify
        ):
            self.register_event(
                PlantDispatchNotificationUpdatedEvent(
                    aggregate_id=self.id,
                    aggregate_type=self.__class__.__name__,
                    event_type=PlantDispatchNotificationUpdatedEvent.__name__,
                )
            )
        if (
            self.notification.overdue_notify is not None
            and self.notification.overdue_notify != notification.overdue_notify
        ):
            self.register_event(
                PlantOverdueNotificationUpdatedEvent(
                    aggregate_id=self.id,
                    aggregate_type=self.__class__.__name__,
                    event_type=PlantOverdueNotificationUpdatedEvent.__name__,
                )
            )
        self.notification = notification

    def notify(
        self,
        notifyee_ids: list[GenericUUID],
        notify_message: str,
    ) -> None:
        channels: list[Literal["email", "line", "notify"]] = ["notify"]
        if self.notification.channels:
            channels.extend(self.notification.channels)

        for notifyee_id in notifyee_ids:
            for notify_channel in channels:
                self.register_event(
                    PlantNotificationTriggeredEvent(
                        aggregate_id=self.id,
                        aggregate_type=self.__class__.__name__,
                        event_type=PlantNotificationTriggeredEvent.__name__,
                        notifyee_id=notifyee_id,
                        notify_channel=notify_channel,
                        notify_message=notify_message,
                    )
                )
