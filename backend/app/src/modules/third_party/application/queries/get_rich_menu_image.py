from dataclasses import dataclass
from typing import BinaryIO

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class GetRichMenuImageQuery(Query[BinaryIO]):
    line_bot_id: GenericUUID
    rich_menu_id: str


@third_party_module.handler(GetRichMenuImageQuery)
async def get_rich_menu_image(
    query: GetRichMenuImageQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_api_provider: LineBotAPIProvider,
) -> BinaryIO:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )
    return await line_bot_api_provider.get_rich_menu_image(
        line_bot=line_bot, rich_menu_id=query.rich_menu_id
    )
