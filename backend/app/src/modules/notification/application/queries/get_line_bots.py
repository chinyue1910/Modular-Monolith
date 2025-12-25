from dataclasses import dataclass

from src.modules.notification.application import notification_module
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import LineBotRepository
from ..dtos import LineBotDTO
from ..assemblers import LineBotAssembler


@dataclass(kw_only=True)
class GetLineBotsQuery(Query[list[LineBotDTO]]): ...


@notification_module.add_query_handler(GetLineBotsQuery)
async def get_line_bots(
    query: GetLineBotsQuery,
    pagination: PaginationQuery | None,
    line_bot_repository: LineBotRepository,
    line_bot_assembler: LineBotAssembler,
) -> list[LineBotDTO] | tuple[int, list[LineBotDTO]]:
    assert query.trigger_by_id is not None

    if pagination is None:
        line_bots = await line_bot_repository.get_by_user_id(query.trigger_by_id)
        return [await line_bot_assembler.to_dto(line_bot) for line_bot in line_bots]

    total, line_bots = await line_bot_repository.get_by_user_id(
        query.trigger_by_id, page=pagination.page, size=pagination.size
    )
    return total, [await line_bot_assembler.to_dto(line_bot) for line_bot in line_bots]
