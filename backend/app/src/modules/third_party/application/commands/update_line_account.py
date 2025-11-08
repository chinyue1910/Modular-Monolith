from dataclasses import dataclass

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository, UserRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateLineAccountCommand(Command):
    line_bot_id: GenericUUID
    line_account_id: GenericUUID
    active: bool
    remark: str | None = None


@third_party_module.add(UpdateLineAccountCommand)
async def update_line_account(
    command: UpdateLineAccountCommand,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot_by_id(
        line_bot_id=command.line_bot_id,
        current_user_id=current_user.id,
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
        await line_bot_repository.persist(line_bot)

    raise ApplicationException(
        f"Line account with ID {command.line_account_id} not found in the specified line bot."
    )
