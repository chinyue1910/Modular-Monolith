from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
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
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    user_repository: UserRepository,
):
    current_user = await oauth2_provider.get_current_user()
    user = await user_repository.get_by_id(current_user.id)
    if set(command.plant_ids) - {plant.id for plant in user.plants} if user else {}:
        raise ApplicationException(
            detail="Some plants do not belong to the current user.", status_code=400
        )

    line_bot = LineBot.create(
        channel_id=command.channel_id,
        channel_name=command.channel_name,
        channel_secret=command.channel_secret,
        channel_access_token=command.channel_access_token,
        created_by_id=current_user.id,
        plant_ids=command.plant_ids,
    )
    await line_bot_repository.add(line_bot)
