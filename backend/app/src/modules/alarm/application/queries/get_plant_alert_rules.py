from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, DeviceTypeEnum, GenericUUID

from ...domain.repositories import AlertRuleRepository
from ...domain.services import AccessPolicyService
from ..dtos import AlertRuleDto


@dataclass(kw_only=True)
class GetPlantAlertRulesQuery(Query[list[AlertRuleDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    device_type: DeviceTypeEnum | None = field(default=None, metadata={"description": "設備類型"})
    search: str | None = field(default=None, metadata={"description": "搜索"})


@alarm_module.register_handler(GetPlantAlertRulesQuery)
async def get_plant_alert_rules(
    query: GetPlantAlertRulesQuery,
    pagination: PaginationQuery | None,
    alert_rule_repository: AlertRuleRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[AlertRuleDto] | tuple[int, list[AlertRuleDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        alert_rules = (
            await alert_rule_repository.get_by_plant_id(
                plant_id=query.plant_id,
                device_type=query.device_type,
                search=query.search,
            )
            if query.plant_id
            else await alert_rule_repository.get_by_user_id(
                user_id=current_user.id,
                device_type=query.device_type,
                search=query.search,
            )
        )
        return [
            AlertRuleDto(
                id=alert_rule.id,
                name=alert_rule.name,
                alert_severity=alert_rule.alert_severity,
                code=alert_rule.code,
                description=alert_rule.description,
                active=alert_rule.active,
            )
            for alert_rule in alert_rules
        ]

    total, alert_rules = (
        await alert_rule_repository.get_by_plant_id(
            plant_id=query.plant_id,
            device_type=query.device_type,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await alert_rule_repository.get_by_user_id(
            user_id=current_user.id,
            device_type=query.device_type,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
    )
    return (
        total,
        [
            AlertRuleDto(
                id=alert_rule.id,
                name=alert_rule.name,
                alert_severity=alert_rule.alert_severity,
                code=alert_rule.code,
                description=alert_rule.description,
                active=alert_rule.active,
            )
            for alert_rule in alert_rules
        ],
    )
