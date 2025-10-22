from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import User, Plant
from .repositories import PlantRepository, UserRepository
from .rules import PlantMustBeAccessibleByCurrentUserRule, UserMustBeDescendantOfCurrentUserRule


class AccessPolicyService(DomainService):
    def __init__(self, user_repository: UserRepository, plant_repository: PlantRepository):
        self._user_repository = user_repository
        self._plant_repository = plant_repository

    async def can_access_user(self, user_id: GenericUUID, current_user_id: GenericUUID) -> User:
        descendants = await self._user_repository.get_descendants(current_user_id)
        self.check_rule(
            UserMustBeDescendantOfCurrentUserRule(
                user_id=user_id,
                descendants_ids=[descendant.id for descendant in descendants],
            )
        )
        return next(descendant for descendant in descendants if descendant.id == user_id)

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)
        self.check_rule(
            PlantMustBeAccessibleByCurrentUserRule(
                plant_id=plant_id,
                plant_ids=[plant.id for plant in plants],
            )
        )
        return next(plant for plant in plants if plant.id == plant_id)
