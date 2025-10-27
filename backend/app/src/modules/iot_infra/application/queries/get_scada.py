from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import ScadaAssembler
from ..dtos import ScadaDto


@dataclass
class GetScadaQuery(Query[ScadaDto]):
    scada_id: GenericUUID


@iot_infra_module.handler(GetScadaQuery)
async def get_scada(
    query: GetScadaQuery,
    oauth2_provider: OAuth2Provider,
    scada_assembler: ScadaAssembler,
    access_policy_service: AccessPolicyService,
) -> ScadaDto:
    current_user = await oauth2_provider.get_current_user()
    scasda = await access_policy_service.can_access_scada(
        scada_id=query.scada_id, current_user_id=current_user.id
    )

    return await scada_assembler.to_dto(scasda)
