from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import LineAccountDTO


@dataclass(kw_only=True)
class GetLineAccountsQuery(Query[list[LineAccountDTO]]):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})


@notification_module.register_handler(GetLineAccountsQuery)
async def get_line_accounts(
    query: GetLineAccountsQuery,
    pagination: PaginationQuery | None,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[LineAccountDTO] | tuple[int, list[LineAccountDTO]]:
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )

    if pagination is None:
        return [
            LineAccountDTO(
                id=line_account.id,
                line_id=line_account.line_id,
                name=line_account.name,
                active=line_account.active,
                remark=line_account.remark,
                created_at=line_account.created_at,
            )
            for line_account in line_bot.line_accounts
        ]

    total = len(line_bot.line_accounts)
    return total, [
        LineAccountDTO(
            id=line_account.id,
            line_id=line_account.line_id,
            name=line_account.name,
            active=line_account.active,
            remark=line_account.remark,
            created_at=line_account.created_at,
        )
        for line_account in line_bot.line_accounts[
            (pagination.page - 1) * pagination.size : pagination.page * pagination.size
        ]
    ]
