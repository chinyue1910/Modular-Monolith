from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import LineBot
from ...domain.repositories import LineBotRepository, UserRepository


@dataclass(kw_only=True)
class CreateLineBotCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID"})
    channel_name: str = field(metadata={"description": "The channel name"})
    channel_secret: str = field(metadata={"description": "The channel secret"})
    channel_access_token: str = field(metadata={"description": "The channel access token"})
    plant_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of plant IDs"}
    )


@notification_module.add_command_handler(CreateLineBotCommand)
async def create_line_bot(
    command: CreateLineBotCommand,
    line_bot_repository: LineBotRepository,
    user_repository: UserRepository,
):
    assert command.trigger_by_id is not None
    user = await user_repository.get_by_id(command.trigger_by_id)
    if set(command.plant_ids) - {plant.id for plant in user.plants} if user else {}:
        raise ApplicationException(
            detail="Some plants do not belong to the current user.", status_code=400
        )

    line_bot = LineBot.create(
        channel_id=command.channel_id,
        channel_name=command.channel_name,
        channel_secret=command.channel_secret,
        channel_access_token=command.channel_access_token,
        created_by_id=command.trigger_by_id,
        plant_ids=command.plant_ids,
    )
    await line_bot_repository.add(line_bot)
