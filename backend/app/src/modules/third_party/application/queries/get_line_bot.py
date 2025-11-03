from dataclasses import asdict, dataclass

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import LineBotDTO


@dataclass(kw_only=True)
class GetLineBotQuery(Query[LineBotDTO]):
    line_bot_id: GenericUUID


@third_party_module.add(GetLineBotQuery)
async def get_line_bot(
    query: GetLineBotQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> LineBotDTO:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot_by_id(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )
    return LineBotDTO(
        **asdict(line_bot),
        plant_names=[plant.name for plant in line_bot.plants if plant.name is not None],
    )
