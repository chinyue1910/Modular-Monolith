from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import User, Role
from .repositories import UserRepository, RoleRepository
from .rules import UserMustBeDescendantOfCurrentUserRule, RoleMustBeCreatedByCurrentUserRule


class AccessPolicyService(DomainService):
    def __init__(self, user_repository: UserRepository, role_repository: RoleRepository):
        self._user_repository: UserRepository = user_repository
        self._role_repository: RoleRepository = role_repository

    async def can_access_user(self, user_id: GenericUUID, current_user_id: GenericUUID) -> User:
        descendants = await self._user_repository.get_descendants(
            current_user_id, include_self=True
        )
        self.check_rule(
            UserMustBeDescendantOfCurrentUserRule(
                user_id=user_id,
                descendants_ids=[descendant.id for descendant in descendants],
            )
        )
        return next(descendant for descendant in descendants if descendant.id == user_id)

    async def can_access_role(self, role_id: GenericUUID, current_user_id: GenericUUID) -> Role:
        created_roles = await self._role_repository.get_by_creator_id(current_user_id)
        self.check_rule(
            RoleMustBeCreatedByCurrentUserRule(
                role_id=role_id,
                created_role_ids=[created_role.id for created_role in created_roles],
            )
        )
        role = next((created_role for created_role in created_roles if created_role.id == role_id))
        return role
