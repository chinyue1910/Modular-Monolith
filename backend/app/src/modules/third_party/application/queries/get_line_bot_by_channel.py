from dataclasses import asdict, dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.third_party.application import third_party_module
from src.seedwork.application.queries import Query

from ...domain.repositories import LineBotRepository
from ...domain.services import AccessPolicyService
from ..dtos import LineBotDTO


@dataclass(kw_only=True)
class GetLineBotByChannelQuery(Query[LineBotDTO]):
    channel_id: str


@third_party_module.add(GetLineBotByChannelQuery)
async def get_line_bot_by_channel(
    query: GetLineBotByChannelQuery,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    access_policy_service: AccessPolicyService,
) -> LineBotDTO:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot_by_channel_id(
        channel_id=query.channel_id, current_user_id=current_user.id
    )
    line_bot.verify()
    await line_bot_repository.persist(line_bot)
    return LineBotDTO(
        **asdict(line_bot),
        plant_names=[plant.name for plant in line_bot.plants if plant.name is not None],
    )
