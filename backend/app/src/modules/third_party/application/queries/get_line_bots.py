from dataclasses import asdict, dataclass

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query

from ...domain.repositories import LineBotRepository
from ..dtos import LineBotDTO


@dataclass(kw_only=True)
class GetLineBotsQuery(Query[list[LineBotDTO]]): ...


@third_party_module.add(GetLineBotsQuery)
async def get_line_bots(
    pagination: PaginationQuery | None,
    line_bot_repository: LineBotRepository,
    oauth2_provider: OAuth2Provider,
) -> list[LineBotDTO] | tuple[int, list[LineBotDTO]]:
    current_user = await oauth2_provider.get_current_user()

    if pagination is None:
        line_bots = await line_bot_repository.get_by_user_id(current_user.id)
        return [
            LineBotDTO(
                **asdict(line_bot),
                plant_names=[plant.name for plant in line_bot.plants if plant.name is not None],
            )
            for line_bot in line_bots
        ]

    total, line_bots = await line_bot_repository.get_by_user_id(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [
        LineBotDTO(
            **asdict(line_bot),
            plant_names=[plant.name for plant in line_bot.plants if plant.name is not None],
        )
        for line_bot in line_bots
    ]
