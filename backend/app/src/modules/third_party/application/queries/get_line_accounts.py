from dataclasses import asdict, dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.third_party.application import third_party_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import LineAccountDTO


@dataclass(kw_only=True)
class GetLineAccountsQuery(Query[list[LineAccountDTO]]):
    line_bot_id: GenericUUID


@third_party_module.add(GetLineAccountsQuery)
async def get_line_accounts(
    query: GetLineAccountsQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[LineAccountDTO] | tuple[int, list[LineAccountDTO]]:
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot_by_id(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )

    if pagination is None:
        return [LineAccountDTO(**asdict(line_account)) for line_account in line_bot.line_accounts]

    total = len(line_bot.line_accounts)
    return total, [
        LineAccountDTO(**asdict(line_account))
        for line_account in line_bot.line_accounts[
            pagination.page * pagination.size : (pagination.page + 1) * pagination.size
        ]
    ]
