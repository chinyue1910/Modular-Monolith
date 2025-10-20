from dataclasses import dataclass

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID
from .entities import User


@dataclass(kw_only=True)
class UserMustBeDescendantOfCurrentUserRule(BusinessRule):
    _message: str = "User must be a descendant of the current user"

    user_id: GenericUUID
    descendants_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.user_id not in self.descendants_ids


@dataclass(kw_only=True)
class UserCannotAssignRoleRule(BusinessRule):
    _message: str = "無權限為該帳號分配角色。"

    assign_role_ids: list[GenericUUID]
    creator: User

    def is_broken(self) -> bool:
        return not set(self.assign_role_ids).issubset(
            {created_role_id for created_role_id in self.creator.created_role_ids}
        )


@dataclass(kw_only=True)
class UserCanOnlyAccessCreatedRolesRule(BusinessRule):
    _message: str = "無權限存取該角色資訊。"

    role_id: GenericUUID
    creator: User

    def is_broken(self) -> bool:
        return self.role_id not in self.creator.created_role_ids
