from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import User, Role
from .repositories import UserRepository, RoleRepository
from .rules import (
    RoleMustBeCreatedByCurrentUserRule,
    UserMustBeDescendantOfCurrentUserRule,
)


class AccessPolicyService(DomainService):
    def __init__(self, user_repository: UserRepository, role_repository: RoleRepository):
        self._user_repository = user_repository
        self._role_repository = role_repository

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
        current_user = await self._user_repository.get_by_id(current_user_id)
        if not current_user:
            raise EntityNotFoundException(
                repository=self._user_repository, entity_id=current_user_id
            )
        created_roles = await self._role_repository.get_by_creator_id(current_user.id)
        self.check_rule(
            RoleMustBeCreatedByCurrentUserRule(
                role_ids=[role_id], created_role_ids=[role.id for role in created_roles]
            )
        )
        role = await self._role_repository.get_by_id(role_id)
        if not role:
            raise EntityNotFoundException(repository=self._role_repository, entity_id=role_id)
        return role
