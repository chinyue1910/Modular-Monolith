from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import User
from .repositories import UserRepository
from .rules import UserMustBeDescendantOfCurrentUserRule


class AccessPolicyService(DomainService):
    def __init__(self, user_repository: UserRepository):
        self._user_repository = user_repository

    async def can_access_user(self, user_id: GenericUUID, current_user_id: GenericUUID) -> User:
        descendants = await self._user_repository.get_descendants(current_user_id)
        self.check_rule(
            UserMustBeDescendantOfCurrentUserRule(
                user_id=user_id,
                descendants_ids=[descendant.id for descendant in descendants],
            )
        )
        return next(descendant for descendant in descendants if descendant.id == user_id)
