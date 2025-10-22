from dataclasses import asdict, dataclass

from src.modules.authentication.application import authentication_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import Scada
from ...domain.repositories import RoleRepository
from ..dtos import ScadaDto


@dataclass
class GetScadasQuery(Query[list[ScadaDto]]): ...


@authentication_module.handler(GetScadasQuery)
async def get_scadas(
    role_repository: RoleRepository, oauth2_provider: OAuth2Provider
) -> list[ScadaDto]:
    current_user = await oauth2_provider.get_current_user()
    roles = await role_repository.get_by_user_id(current_user.id)
    scada_mapper: dict[GenericUUID, Scada] = {}

    for role in roles:
        for scada in role.scadas:
            if scada.id not in scada_mapper:
                scada_mapper[scada.id] = scada
            else:
                scada_mapper[scada.id].local = max(scada_mapper[scada.id].local, scada.local)
                scada_mapper[scada.id].remote = max(scada_mapper[scada.id].remote, scada.remote)

    return [ScadaDto(**asdict(scada)) for scada in scada_mapper.values()]
