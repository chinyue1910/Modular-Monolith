from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateLineAccountCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    line_account_id: GenericUUID = field(metadata={"description": "The ID of the Line account"})
    active: bool = field(metadata={"description": "Whether the Line account is active"})
    remark: str | None = field(
        metadata={"description": "The new remark for the Line account"}, default=None
    )


@notification_module.add_command_handler(UpdateLineAccountCommand)
async def update_line_account(
    command: UpdateLineAccountCommand,
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
):
    assert command.trigger_by_id is not None
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id,
        current_user_id=command.trigger_by_id,
    )

    if next(
        (
            line_account
            for line_account in line_bot.line_accounts
            if line_account.id == command.line_account_id
        ),
        None,
    ):
        line_bot.update_line_account(
            line_account_id=command.line_account_id,
            active=command.active,
            remark=command.remark,
        )
        return await line_bot_repository.persist(line_bot)

    raise ApplicationException(
        f"Line account with ID {command.line_account_id} not found in the specified line bot."
    )
