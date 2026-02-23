from dataclasses import dataclass

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import Query

from ...domain.value_objects import AlertSeverity
from ..dtos import AlertSeverityDto


@dataclass
class GetAlertSeverity(Query[list[AlertSeverityDto]]): ...


@alarm_module.register_handler(GetAlertSeverity)
async def get_alert_severities() -> list[AlertSeverityDto]:
    return [
        AlertSeverityDto(
            name=AlertSeverity.low.value,
            value="低級",
        ),
        AlertSeverityDto(
            name=AlertSeverity.medium.value,
            value="中級",
        ),
        AlertSeverityDto(
            name=AlertSeverity.high.value,
            value="高級",
        ),
    ]
