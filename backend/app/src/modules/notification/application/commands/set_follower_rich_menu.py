from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class SetFollowerRichMenuCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})
    user_id: str = field(metadata={"description": "The user ID of the Line account"})


@notification_module.add_command_handler(SetFollowerRichMenuCommand)
async def set_follower_rich_menu(
    command: SetFollowerRichMenuCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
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

    if line_account and line_bot.rich_menu_member:
        return await line_bot_api_provider.set_user_rich_menu(
            line_bot=line_bot, user_id=command.user_id, rich_menu=line_bot.rich_menu_member
        )

    if line_bot.rich_menu_default:
        await line_bot_api_provider.set_user_rich_menu(
            line_bot=line_bot, user_id=command.user_id, rich_menu=line_bot.rich_menu_default
        )
