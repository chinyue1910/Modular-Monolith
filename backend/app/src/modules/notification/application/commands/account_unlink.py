from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository
from src.modules.authentication.application.providers import OAuth2Provider
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class AccountUnlinkCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line Bot"})
    line_account_id: GenericUUID = field(
        metadata={"description": "The ID of the Line Account to unlink"}
    )


@notification_module.add_command_handler(AccountUnlinkCommand)
async def account_unlink(
    command: AccountUnlinkCommand,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id,
        current_user_id=current_user.id,
    )

    line_bot.unlink_line_account(line_account_id=command.line_account_id)
    await line_bot_repository.persist(line_bot)
