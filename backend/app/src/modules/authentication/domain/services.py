from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.domain.exceptions import EntityNotFoundException

from .entities import User
from .repositories import UserRepository
from .rules import (
    UserMustBeDescendantOfCurrentUserRule,
    UserCannotAssignRoleRule,
)


class UserHierarchyService(DomainService):
    def __init__(self, user_repository: UserRepository):
        self._user_repository = user_repository

    async def is_descendant(self, user_id: GenericUUID, current_user_id: GenericUUID) -> User:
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

    async def assign_role(self, user_id: GenericUUID, role_ids: list[GenericUUID]) -> User:
        user = await self._user_repository.get_by_id(user_id)
        if not user:
            raise EntityNotFoundException(repository=self._user_repository, entity_id=user_id)

        creator = (
            await self._user_repository.get_by_id(user.created_by_id)
            if user.created_by_id
            else None
        )
        if not creator:
            raise EntityNotFoundException(
                repository=self._user_repository, entity_id=user.created_by_id
            )

        self.check_rule(UserCannotAssignRoleRule(assign_role_ids=role_ids, creator=creator))
        user.role_ids = role_ids
        await self._user_repository.persist(user)
        return user
