from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import LineBotDTO
from ..assemblers import LineBotAssembler


@dataclass(kw_only=True)
class GetLineBotQuery(Query[LineBotDTO]):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})


@notification_module.add_query_handler(GetLineBotQuery)
async def get_line_bot(
    query: GetLineBotQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_assembler: LineBotAssembler,
) -> LineBotDTO:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )
    return await line_bot_assembler.to_dto(line_bot)
