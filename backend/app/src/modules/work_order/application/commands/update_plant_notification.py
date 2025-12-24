from dataclasses import dataclass, field
from typing import Literal
from datetime import time

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import PlantRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdatePlantNotificationCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    email_notify: bool = field(metadata={"description": "email 通知"})
    line_notify: bool = field(metadata={"description": "line 通知"})
    reject_notify: bool = field(metadata={"description": "拒絕通知"})
    dispatch_notify: bool = field(metadata={"description": "派工通知"})
    dispatch_offset_minutes: int | None = field(metadata={"description": "派工通知提前分鐘數"})
    dispatch_notify_at: time | None = field(metadata={"description": "派工通知時間"})
    overdue_notify: bool = field(metadata={"description": "逾期通知"})
    overdue_offset_minutes: int | None = field(metadata={"description": "逾期通知提前分鐘數"})
    overdue_notify_at: time | None = field(metadata={"description": "逾期通知時間"})
    cancel_notify: bool = field(metadata={"description": "取消通知"})

    channels: list[Literal["email", "line"]] | None = field(
        init=False, metadata={"description": "通知通道"}
    )

    def __post_init__(self) -> None:
        self.channels = (
            ["email", "line"]
            if self.email_notify and self.line_notify
            else ["email"]
            if self.email_notify
            else ["line"]
            if self.line_notify
            else None
        )
        if self.dispatch_notify and not self.dispatch_offset_minutes:
            raise ValueError("dispatch_offset_minutes is required when dispatch_notify is True")

        if (
            self.dispatch_offset_minutes
            and self.dispatch_offset_minutes >= 60 * 24
            and not self.dispatch_notify_at
        ):
            raise ValueError(
                "dispatch_notify_at is required when dispatch_offset_minutes is greater than or equal to 60 * 24"
            )

        if self.overdue_notify and not self.overdue_offset_minutes:
            raise ValueError("overdue_offset_minutes is required when overdue_notify is True")

        if (
            self.overdue_offset_minutes
            and self.overdue_offset_minutes >= 60 * 24
            and not self.overdue_notify_at
        ):
            raise ValueError(
                "overdue_notify_at is required when overdue_offset_minutes is greater than or equal to 60 * 24"
            )


@work_order_module.add_command_handler(UpdatePlantNotificationCommand)
async def update_plant_notification(
    command: UpdatePlantNotificationCommand,
    oauth2_provider: OAuth2Provider,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=command.plant_id, current_user_id=current_user.id
    )
    plant.update_notification(
        channels=command.channels,
        reject_notify=command.reject_notify,
        dispatch_notify=command.dispatch_notify,
        dispatch_offset_minutes=command.dispatch_offset_minutes,
        dispatch_notify_at=command.dispatch_notify_at,
        overdue_notify=command.overdue_notify,
        overdue_offset_minutes=command.overdue_offset_minutes,
        overdue_notify_at=command.overdue_notify_at,
        cancel_notify=command.cancel_notify,
    )
    await plant_repository.persist(plant)
