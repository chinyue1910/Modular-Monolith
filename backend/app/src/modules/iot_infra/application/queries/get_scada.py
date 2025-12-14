from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import ScadaDto
from ..assemblers import ScadaAssembler


@dataclass
class GetScadaQuery(Query[ScadaDto]):
    scada_id: GenericUUID = field(
        metadata={"description": "The ID of the SCADA system to retrieve"}
    )


@iot_infra_module.add_query_handler(GetScadaQuery)
async def get_scada(
    query: GetScadaQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    scada_assembler: ScadaAssembler,
) -> ScadaDto:
    current_user = await oauth2_provider.get_current_user()
    scada = await access_policy_service.can_access_scada(
        scada_id=query.scada_id, current_user_id=current_user.id
    )

    return await scada_assembler.to_dto(scada)
