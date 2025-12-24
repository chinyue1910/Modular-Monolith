from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class DeleteLineBotCommand(Command):
    line_bot_id: GenericUUID = field(
        metadata={"description": "The ID of the Line Bot to be deleted"}
    )


@notification_module.add_command_handler(DeleteLineBotCommand)
async def delete_line_bot(
    command: DeleteLineBotCommand,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )
    await line_bot_repository.remove(line_bot)
