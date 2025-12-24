from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import LineBotRepository


@dataclass(kw_only=True)
class VerifyLineBotCommand(Command):
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})


@notification_module.add_command_handler(VerifyLineBotCommand)
async def verify_line_bot(command: VerifyLineBotCommand, line_bot_repository: LineBotRepository):
    line_bot = await line_bot_repository.get_by_channel_id(command.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found or not verified.", status_code=404)

    line_bot.verify()
    await line_bot_repository.persist(line_bot)
