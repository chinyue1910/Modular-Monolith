from src.seedwork.domain.rules import BusinessRule
from dataclasses import dataclass
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class UserMustBeDescendantOfCurrentUserRule(BusinessRule):
    _message: str = "User must be a descendant of the current user"

    user_id: GenericUUID
    current_user_id: GenericUUID
