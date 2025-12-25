from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository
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
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
):
    assert command.trigger_by_id is not None
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id,
        current_user_id=command.trigger_by_id,
    )

    line_bot.unlink_line_account(line_account_id=command.line_account_id)
    await line_bot_repository.persist(line_bot)
