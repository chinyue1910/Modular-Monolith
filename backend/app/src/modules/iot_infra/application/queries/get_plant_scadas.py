from dataclasses import dataclass, asdict

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...application.dtos import ScadaDto
from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService


@dataclass
class GetPlantScadasQuery(Query[list[ScadaDto]]):
    plant_id: GenericUUID | None = None


@iot_infra_module.add(GetPlantScadasQuery)
async def get_plant_scadas(
    query: GetPlantScadasQuery,
    pagination: PaginationQuery | None,
    scada_repository: ScadaRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[ScadaDto] | tuple[int, list[ScadaDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )
    if pagination is None:
        scadas = (
            await scada_repository.get_by_plant_id(query.plant_id)
            if query.plant_id
            else await scada_repository.get_by_user_id(current_user.id)
        )
        return [
            ScadaDto(
                id=scada.id,
                name=scada.name,
                active=scada.active,
                json_setting=scada.json_setting,
                creator=scada.creator.name if scada.creator else None,
                created_at=scada.timestamp.created_at,
                page=scada.route.page,
                path=scada.route.path,
            )
            for scada in scadas
        ]

    total, scadas = (
        await scada_repository.get_by_plant_id(
            query.plant_id, page=pagination.page, size=pagination.size
        )
        if query.plant_id
        else await scada_repository.get_by_user_id(
            current_user.id, page=pagination.page, size=pagination.size
        )
    )
    return total, [
        ScadaDto(
            id=scada.id,
            name=scada.name,
            active=scada.active,
            json_setting=scada.json_setting,
            creator=scada.creator.name if scada.creator else None,
            created_at=scada.timestamp.created_at,
            page=scada.route.page,
            path=scada.route.path,
        )
        for scada in scadas
    ]
