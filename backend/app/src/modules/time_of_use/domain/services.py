from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Plant
from .repositories import PlantRepository
from .rules import PlantMustBeAccessibleByCurrentUserRule
from src.seedwork.domain.exceptions import EntityNotFoundException


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
    ):
        self._plant_repository = plant_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)
        self.check_rule(
            PlantMustBeAccessibleByCurrentUserRule(
                plant_id=plant_id,
                plant_ids=[plant.id for plant in plants],
            )
        )

        plant = next((plant for plant in plants if plant.id == plant_id), None)
        if not plant:
            raise EntityNotFoundException(self._plant_repository, entity_id=plant_id)

        return plant
