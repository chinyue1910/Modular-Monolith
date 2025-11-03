from dataclasses import dataclass

from src.modules.third_party.application import third_party_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class ToggleRichMenuCommand(Command):
    channel_id: str
    user_id: str


@third_party_module.add(ToggleRichMenuCommand)
async def toggle_rich_menu(
    command: ToggleRichMenuCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    await line_bot_api_provider.toggle_rich_menu(line_bot=line_bot, user_id=command.user_id)
