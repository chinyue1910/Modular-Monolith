from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class MemberBindingCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})
    reply_token: str = field(metadata={"description": "The reply token from Line"})
    user_id: str = field(metadata={"description": "The user ID of the Line account"})
    base_url: str = field(metadata={"description": "The base URL for reply"})


@notification_module.add_command_handler(MemberBindingCommand)
async def member_binding(
    command: MemberBindingCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    line_account = next(
        (account for account in line_bot.line_accounts if account.line_id == command.user_id),
        None,
    )

    # 已是該 LINE Bot 的會員，切換 Rich Menu
    if line_account and line_account.active:
        if line_bot.rich_menu_member:
            await line_bot_api_provider.set_user_rich_menu(
                line_bot=line_bot,
                user_id=command.user_id,
                rich_menu=line_bot.rich_menu_member,
            )
        return await line_bot_api_provider.reply_text_message(
            line_bot=line_bot,
            reply_token=command.reply_token,
            text="您已經是會員了喔！",
        )

    # 已是該 LINE Bot 的會員，但遭管理員停用，需聯繫管理員開通
    if line_account and not line_account.active:
        if line_bot.rich_menu_default:
            await line_bot_api_provider.set_user_rich_menu(
                line_bot=line_bot,
                user_id=command.user_id,
                rich_menu=line_bot.rich_menu_default,
            )
        return await line_bot_api_provider.reply_text_message(
            line_bot=line_bot,
            reply_token=command.reply_token,
            text="您已經綁定過了，請聯繫管理員。",
        )

    # 已綁定 line 帳號，直接關聯 LINE Bot
    line_bots = await line_bot_repository.get_all()
    if line_account := next(
        (
            account
            for bot in line_bots
            if bot.id != line_bot.id
            for account in bot.line_accounts
            if account.line_id == command.user_id
        ),
        None,
    ):
        line_bot.link_line_account(line_account)
        await line_bot_repository.persist(line_bot)
        if line_bot.rich_menu_member:
            await line_bot_api_provider.set_user_rich_menu(
                line_bot=line_bot,
                user_id=command.user_id,
                rich_menu=line_bot.rich_menu_member,
            )
        return await line_bot_api_provider.reply_text_message(
            line_bot=line_bot,
            reply_token=command.reply_token,
            text="您已成功綁定 LINE 帳號！",
        )

    await line_bot_api_provider.reply_binding_url(
        line_bot=line_bot,
        user_id=command.user_id,
        reply_token=command.reply_token,
        base_url=command.base_url,
    )
