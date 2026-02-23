from dataclasses import dataclass, field
from typing import Literal

from src.modules.alarm.application import alarm_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdatePlantNotificationCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    email_notify: bool = field(metadata={"description": "email 通知"})
    line_notify: bool = field(metadata={"description": "line 通知"})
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


@alarm_module.register_handler(UpdatePlantNotificationCommand)
async def update_plant_notification(
    command: UpdatePlantNotificationCommand,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    plant = await access_policy_service.can_access_plant(
        plant_id=command.plant_id, current_user_id=current_user.id
    )

    plant.update_notification(channels=command.channels)
    await plant_repository.persist(plant)
