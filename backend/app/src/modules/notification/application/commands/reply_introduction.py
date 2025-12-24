from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class ReplyIntroductionCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID"})
    reply_token: str = field(metadata={"description": "The reply token"})
    host: str = field(metadata={"description": "The host URL for static resources"})


@notification_module.add_command_handler(ReplyIntroductionCommand)
async def reply_introduction(
    command: ReplyIntroductionCommand,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    await line_bot_api_provider.reply_image_message(
        line_bot=line_bot,
        reply_token=command.reply_token,
        image_url=f"{command.host}/static/introduction.png",
        preview_image_url=f"{command.host}/static/introduction.png",
    )
