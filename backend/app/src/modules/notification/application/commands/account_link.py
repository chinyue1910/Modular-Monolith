from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository, UserRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class AccountLinkCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID of the Line bot"})
    user_id: str = field(metadata={"description": "The Line user ID"})
    success: bool = field(metadata={"description": "Whether the account link was successful"})
    two_factor_secret: str = field(metadata={"description": "The two-factor authentication secret"})


@notification_module.add_command_handler(AccountLinkCommand)
async def account_link(
    command: AccountLinkCommand,
    user_repository: UserRepository,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    if not command.success:
        return await line_bot_api_provider.reply_text_message(
            line_bot=line_bot,
            reply_token=command.user_id,
            text="帳號綁定失敗，請稍後再試。",
        )

    user = await user_repository.get_by_two_factor_secret(command.two_factor_secret)
    if not user:
        return await line_bot_api_provider.reply_text_message(
            line_bot=line_bot,
            reply_token=command.user_id,
            text="帳號綁定失敗，請稍後再試。",
        )

    display_name = await line_bot_api_provider.get_profile(
        line_bot=line_bot, user_id=command.user_id
    )

    line_bot.create_line_account(line_id=command.user_id, name=display_name, user_id=user.id)
    await line_bot_repository.persist(line_bot)

    if line_bot.rich_menu_member:
        await line_bot_api_provider.set_user_rich_menu(
            line_bot=line_bot, user_id=command.user_id, rich_menu=line_bot.rich_menu_member
        )
    await line_bot_api_provider.push_message(
        line_bot=line_bot,
        to=command.user_id,
        text="帳號綁定成功！歡迎使用。",
    )
