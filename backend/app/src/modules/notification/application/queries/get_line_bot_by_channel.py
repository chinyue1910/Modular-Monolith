from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.queries import Query

from src.seedwork.application.exceptions import ApplicationException
from ..dtos import LineBotDTO
from ..assemblers import LineBotAssembler
from ...domain.repositories import LineBotRepository


@dataclass(kw_only=True)
class GetLineBotByChannelQuery(Query[LineBotDTO]):
    channel_id: str = field(metadata={"description": "The channel ID of the Line Bot"})


@notification_module.add_query_handler(GetLineBotByChannelQuery)
async def get_line_bot_by_channel(
    query: GetLineBotByChannelQuery,
    line_bot_repository: LineBotRepository,
    line_bot_assembler: LineBotAssembler,
) -> LineBotDTO:
    line_bot = await line_bot_repository.get_by_channel_id(query.channel_id)
    if not line_bot:
        raise ApplicationException(detail="Line bot not found.", status_code=404)
    return await line_bot_assembler.to_dto(line_bot)
