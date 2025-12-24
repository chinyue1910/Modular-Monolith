from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import PlantNotificationDto


@dataclass(kw_only=True)
class GetPlantNotificationQuery(Query[PlantNotificationDto]):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})


@work_order_module.add_query_handler(GetPlantNotificationQuery)
async def get_plant_notification(
    query: GetPlantNotificationQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> PlantNotificationDto:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )

    return PlantNotificationDto(
        id=plant.id,
        email_notify=plant.notification.channels is not None
        and "email" in plant.notification.channels,
        line_notify=plant.notification.channels is not None
        and "line" in plant.notification.channels,
        reject_notify=plant.notification.reject_notify,
        dispatch_notify=plant.notification.dispatch_notify is not None,
        dispatch_offset_minutes=plant.notification.dispatch_notify.offset_minutes
        if plant.notification.dispatch_notify is not None
        else None,
        dispatch_notify_at=plant.notification.dispatch_notify.notify_at
        if plant.notification.dispatch_notify is not None
        else None,
        overdue_notify=plant.notification.overdue_notify is not None,
        overdue_offset_minutes=plant.notification.overdue_notify.offset_minutes
        if plant.notification.overdue_notify is not None
        else None,
        overdue_notify_at=plant.notification.overdue_notify.notify_at
        if plant.notification.overdue_notify is not None
        else None,
        cancel_notify=plant.notification.cancel_notify,
    )
