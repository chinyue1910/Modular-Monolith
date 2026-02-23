from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import PlantNotificationDto


@dataclass(kw_only=True)
class GetPlantNotificationQuery(Query[PlantNotificationDto]):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})


@alarm_module.register_handler(GetPlantNotificationQuery)
async def get_plant_notification(
    query: GetPlantNotificationQuery,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> PlantNotificationDto:
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )

    return PlantNotificationDto(
        id=plant.id,
        email_notify=plant.notification.channels is not None
        and "email" in plant.notification.channels,
        line_notify=plant.notification.channels is not None
        and "line" in plant.notification.channels,
    )
