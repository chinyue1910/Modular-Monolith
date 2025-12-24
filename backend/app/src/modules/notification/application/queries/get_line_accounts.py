from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.notification.application import notification_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import LineAccountDTO


@dataclass(kw_only=True)
class GetLineAccountsQuery(Query[list[LineAccountDTO]]):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})


@notification_module.add_query_handler(GetLineAccountsQuery)
async def get_line_accounts(
    query: GetLineAccountsQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[LineAccountDTO] | tuple[int, list[LineAccountDTO]]:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )

    if pagination is None:
        return [
            LineAccountDTO(**line_account.to_dict(exclude={"user_id"}))
            for line_account in line_bot.line_accounts
        ]

    total = len(line_bot.line_accounts)
    return total, [
        LineAccountDTO(**line_account.to_dict(exclude={"user_id"}))
        for line_account in line_bot.line_accounts[
            (pagination.page - 1) * pagination.size : pagination.page * pagination.size
        ]
    ]
