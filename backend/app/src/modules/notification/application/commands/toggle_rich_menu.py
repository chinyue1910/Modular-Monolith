from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository, UserRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class ToggleRichMenuCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})
    user_id: str = field(metadata={"description": "The user ID of the Line account"})


@notification_module.add_command_handler(ToggleRichMenuCommand)
async def toggle_rich_menu(
    command: ToggleRichMenuCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
    user_repository: UserRepository,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    line_account = next(
        (
            line_account
            for line_account in line_bot.line_accounts
            if line_account.line_id == command.user_id and line_account.active
        ),
        None,
    )

    if not line_account:
        raise ApplicationException(detail="Line account not found or not active.", status_code=404)

    user = await user_repository.get_by_id(line_account.user_id)
    if not user or not user.is_verified or not user.is_root:
        raise ApplicationException(
            detail="User not authorized to toggle rich menu.", status_code=403
        )

    await line_bot_api_provider.toggle_rich_menu(line_bot=line_bot, user_id=command.user_id)
