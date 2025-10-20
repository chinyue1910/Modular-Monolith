from dataclasses import asdict, dataclass


from src.modules.shared.domain.value_objects import ScadaId, UserId
from src.seedwork.application.queries import Query

from ...domain.entities import Scada
from ...domain.repositories import RoleRepository, UserRepository
from ..dtos import ScadaDto


@dataclass
class GetScadasQuery(Query[list[ScadaDto]]):
    current_user_id: UserId



async def get_scadas(
    query: GetScadasQuery,
    user_repository: UserRepository,
    role_repository: RoleRepository,
) -> list[ScadaDto]:
    user = await user_repository.get_by_id(query.current_user_id)
    roles = [await role_repository.get_by_id(role_id) for role_id in user.role_ids]
    scada_mapper: dict[ScadaId, Scada] = {}

    for role in roles:
        for scada in role.scadas:
            if scada.id not in scada_mapper:
                scada_mapper[scada.id] = scada
            else:
                scada_mapper[scada.id].local = max(scada_mapper[scada.id].local, scada.local)
                scada_mapper[scada.id].remote = max(scada_mapper[scada.id].remote, scada.remote)
    scadas = scada_mapper.values()
    return [ScadaDto(**asdict(scada)) for scada in scadas]
