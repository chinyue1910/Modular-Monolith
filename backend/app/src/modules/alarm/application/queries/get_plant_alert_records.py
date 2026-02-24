from dataclasses import dataclass, field
from datetime import date, datetime

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AlertRecordRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AlertSeverity
from ..dtos import AlertRecordDto
from ..assemblers import AlertRecordAssembler


@dataclass(kw_only=True)
class GetPlantAlertRecordsQuery(Query[list[AlertRecordDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    alert_severity: list[AlertSeverity] | None = field(
        default=None, metadata={"description": "警報等級"}
    )
    device_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "設備 ID"})
    acked_status: bool | None = field(default=None, metadata={"description": "是否已確認"})
    start: date | None = field(default=None, metadata={"description": "開始日期"})
    end: date | None = field(default=None, metadata={"description": "結束日期"})
    search: str | None = field(default=None, metadata={"description": "搜索"})
    start_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "開始時間"}
    )
    end_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "結束時間"}
    )

    def __post_init__(self) -> None:
        if self.start:
            self.start_datetime = datetime.combine(self.start, datetime.min.time())
        if self.end:
            self.end_datetime = datetime.combine(self.end, datetime.max.time())


@alarm_module.register_handler(GetPlantAlertRecordsQuery)
async def get_plant_alert_records(
    query: GetPlantAlertRecordsQuery,
    pagination: PaginationQuery | None,
    alert_record_repository: AlertRecordRepository,
    access_policy_service: AccessPolicyService,
    alert_record_assembler: AlertRecordAssembler,
    current_user: CurrentUser,
) -> list[AlertRecordDto] | tuple[int, list[AlertRecordDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        alert_records = (
            await alert_record_repository.get_by_plant_id(
                plant_id=query.plant_id,
                alert_severity=query.alert_severity,
                device_ids=query.device_ids,
                acked_status=query.acked_status,
                start_time=query.start_datetime,
                end_time=query.end_datetime,
                search=query.search,
            )
            if query.plant_id
            else await alert_record_repository.get_by_user_id(
                user_id=current_user.id,
                alert_severity=query.alert_severity,
                device_ids=query.device_ids,
                acked_status=query.acked_status,
                start_time=query.start_datetime,
                end_time=query.end_datetime,
                search=query.search,
            )
        )
        return [await alert_record_assembler.to_dto(alert_record) for alert_record in alert_records]

    total, alert_records = (
        await alert_record_repository.get_by_plant_id(
            plant_id=query.plant_id,
            alert_severity=query.alert_severity,
            device_ids=query.device_ids,
            acked_status=query.acked_status,
            start_time=query.start_datetime,
            end_time=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await alert_record_repository.get_by_user_id(
            user_id=current_user.id,
            alert_severity=query.alert_severity,
            device_ids=query.device_ids,
            acked_status=query.acked_status,
            start_time=query.start_datetime,
            end_time=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
    )
    return (
        total,
        [await alert_record_assembler.to_dto(alert_record) for alert_record in alert_records],
    )
