from dataclasses import dataclass, field
from typing import override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class UserMustBeDescendantOfCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該使用者資訊"

    user_id: GenericUUID = field(metadata={"description": "The ID of the user to check"})
    descendants_ids: list[GenericUUID] = field(
        metadata={"description": "List of descendant user IDs of the current user"}
    )

    @override
    def is_broken(self) -> bool:
        return self.user_id not in self.descendants_ids


@dataclass(kw_only=True)
class RoleMustBeCreatedByCurrentUserRule(BusinessRule):
    _message: str = "無權限操作該角色"

    role_id: GenericUUID = field(metadata={"description": "The ID of the role to check"})
    created_role_ids: list[GenericUUID] = field(
        metadata={"description": "List of role IDs created by the current user"}
    )

    @override
    def is_broken(self) -> bool:
        return self.role_id not in self.created_role_ids
