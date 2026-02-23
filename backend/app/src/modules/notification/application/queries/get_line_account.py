from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.services import AccessPolicyService
from ..dtos import LineAccountDTO


@dataclass(kw_only=True)
class GetLineAccountQuery(Query[LineAccountDTO]):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    line_account_id: GenericUUID = field(metadata={"description": "The ID of the Line account"})


@notification_module.register_handler(GetLineAccountQuery)
async def get_line_account(
    query: GetLineAccountQuery,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> LineAccountDTO:
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=query.line_bot_id, current_user_id=current_user.id
    )
    line_account = next(
        (
            line_account
            for line_account in line_bot.line_accounts
            if line_account.id == query.line_account_id
        ),
        None,
    )
    if not line_account:
        raise ApplicationException(
            f"Line account with ID {query.line_account_id} not found in the specified line bot."
        )

    return LineAccountDTO(
        id=line_account.id,
        line_id=line_account.line_id,
        name=line_account.name,
        active=line_account.active,
        remark=line_account.remark,
        created_at=line_account.created_at,
    )
