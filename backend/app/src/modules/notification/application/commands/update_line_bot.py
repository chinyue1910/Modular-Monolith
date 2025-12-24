from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository, UserRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateLineBotCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})
    channel_name: str = field(metadata={"description": "The channel name of the Line Bot"})
    channel_secret: str = field(metadata={"description": "The channel secret of the Line Bot"})
    channel_access_token: str = field(
        metadata={"description": "The channel access token of the Line Bot"}
    )
    plant_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of plant IDs"}
    )


@notification_module.add_command_handler(UpdateLineBotCommand)
async def update_line_bot(
    command: UpdateLineBotCommand,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    user_repository: UserRepository,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    user = await user_repository.get_by_id(current_user.id)
    if set(command.plant_ids) - {plant.id for plant in user.plants} if user else {}:
        raise ApplicationException(
            detail="Some plants do not belong to the current user.", status_code=400
        )

    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )

    line_bot.update_credentials(
        channel_id=command.channel_id,
        channel_name=command.channel_name,
        channel_secret=command.channel_secret,
        channel_access_token=command.channel_access_token,
    )
    await line_bot_repository.persist(line_bot)
