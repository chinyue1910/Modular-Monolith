from dataclasses import dataclass, field
from datetime import date

from src.modules.ems.application import ems_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID, CurrentUser

from ...domain.services import AccessPolicyService
from ...domain.repositories import PlantRepository


@dataclass
class CreateContractedDemandCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場ID"})
    contracted_demand: float = field(metadata={"description": "契約需量"})
    effective_date: date = field(metadata={"description": "生效日期"})


@ems_module.register_handler(CreateContractedDemandCommand)
async def create_contracted_demand(
    command: CreateContractedDemandCommand,
    access_policy_service: AccessPolicyService,
    plant_repository: PlantRepository,
    current_user: CurrentUser,
):
    plant = await access_policy_service.can_access_plant(
        plant_id=command.plant_id, current_user_id=current_user.id
    )
    plant.create_contracted_demand(
        contracted_demand=command.contracted_demand, effective_date=command.effective_date
    )
    await plant_repository.persist(plant)
