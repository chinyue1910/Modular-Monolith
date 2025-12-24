from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.services import AccessPolicyService
from ..dtos import LineAccountDTO


@dataclass(kw_only=True)
class GetLineAccountQuery(Query[LineAccountDTO]):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    line_account_id: GenericUUID = field(metadata={"description": "The ID of the Line account"})


@notification_module.add_query_handler(GetLineAccountQuery)
async def get_line_account(
    query: GetLineAccountQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> LineAccountDTO:
    current_user = await oauth2_provider.get_current_user()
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

    return LineAccountDTO(**line_account.to_dict(exclude={"user_id"}))
