from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...application.dtos import ScadaDto
from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService
from ..assemblers import ScadaAssembler


@dataclass
class GetPlantScadasQuery(Query[list[ScadaDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter SCADA systems"}
    )


@iot_infra_module.add_query_handler(GetPlantScadasQuery)
async def get_plant_scadas(
    query: GetPlantScadasQuery,
    pagination: PaginationQuery | None,
    scada_repository: ScadaRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    scada_accembler: ScadaAssembler,
) -> list[ScadaDto] | tuple[int, list[ScadaDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )
    if pagination is None:
        scadas = (
            await scada_repository.get_by_plant_id(query.plant_id)
            if query.plant_id
            else await scada_repository.get_by_user_id(current_user.id)
        )
        return [await scada_accembler.to_dto(scada) for scada in scadas]

    total, scadas = (
        await scada_repository.get_by_plant_id(
            query.plant_id, page=pagination.page, size=pagination.size
        )
        if query.plant_id
        else await scada_repository.get_by_user_id(
            current_user.id, page=pagination.page, size=pagination.size
        )
    )
    return total, [await scada_accembler.to_dto(scada) for scada in scadas]
