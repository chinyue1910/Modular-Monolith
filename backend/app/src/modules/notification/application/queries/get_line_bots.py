from dataclasses import dataclass

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import LineBotRepository
from ..dtos import LineBotDTO
from ..assemblers import LineBotAssembler


@dataclass(kw_only=True)
class GetLineBotsQuery(Query[list[LineBotDTO]]): ...


@notification_module.add_query_handler(GetLineBotsQuery)
async def get_line_bots(
    pagination: PaginationQuery | None,
    line_bot_repository: LineBotRepository,
    oauth2_provider: OAuth2Provider,
    line_bot_assembler: LineBotAssembler,
) -> list[LineBotDTO] | tuple[int, list[LineBotDTO]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        line_bots = await line_bot_repository.get_by_user_id(current_user.id)
        return [await line_bot_assembler.to_dto(line_bot) for line_bot in line_bots]

    total, line_bots = await line_bot_repository.get_by_user_id(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [await line_bot_assembler.to_dto(line_bot) for line_bot in line_bots]
